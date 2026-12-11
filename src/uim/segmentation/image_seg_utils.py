#!/usr/bin/env python

"""
Image (non-text) segmentation utility functions of the UIED pipeline.

Based on Xie et al.'s Python implementation available at
https://github.com/MulongXie/UIED (Apache-2.0, see LICENSE).

Modified for UIM by Mark Colley, 2026:
    * Region boundaries are computed with NumPy from the flood-fill mask
      instead of a Python loop over all region pixels.
    * Flood fills mark the newest region with a temporary mask value and
      read it from the returned bounding rectangle, so the full mask is no
      longer copied for every seed.
    * Line removal and the pairwise box relations of the merge steps are
      vectorized with NumPy. The detected elements are unchanged.
    * ``is_block`` sums binary rows as integers. With NumPy 2, Python's
      built-in ``sum`` over a uint8 row wrapped around at 256, so large
      components were labeled "Block" too often.
    * The unused ``compos_containment`` step, the CNN classifier helpers, and
      the OpenCV debug windows were removed.

    Kept upstream behavior (documented for reproducibility):
    * ``gray_to_gradient`` wraps gradient sums above 255 modulo 256.
    * ``binarization`` passes the tuple ``(3, 3)`` as the morphological
      kernel, which OpenCV reads as a 2 x 1 structuring element.
    * Seed checks read ``mask[row, column]`` without the one-pixel offset of
      the flood-fill mask.
"""


# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

# Third-party modules
import cv2
import numpy as np

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Amir Hossein Kargaran, Markku Laine, Mark Colley"
__date__ = "2026-12-09"
__email__ = "markku.laine@aalto.fi"
__version__ = "2.0"


# ----------------------------------------------------------------------------
# Constants
# ----------------------------------------------------------------------------

# Temporary flood-fill mask value of the region filled last. Older regions
# keep the value 1. Any non-zero mask value stops a flood fill.
_NEW_REGION: int = 2
_FLOOD_FILL_FLAGS: int = 4 | cv2.FLOODFILL_MASK_ONLY | (_NEW_REGION << 8)


# ----------------------------------------------------------------------------
# Image segmentation utility functions
# ----------------------------------------------------------------------------


def resize_by_longest_edge(org_im, resize_length):
    height, width = org_im.shape[:2]
    w_h_ratio = width / height

    if height > width:
        resize_w = resize_length * w_h_ratio
        resize_img = cv2.resize(org_im, (int(resize_w), int(resize_length)))
        return resize_img
    else:
        resize_h = resize_length / w_h_ratio
        resize_img = cv2.resize(org_im, (int(resize_length), int(resize_h)))
        return resize_img


def gray_to_gradient(img):
    if len(img.shape) == 3:
        img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    img_f = img.astype(np.float64)

    kernel_h = np.array([[0, 0, 0], [0, -1.0, 1.0], [0, 0, 0]])
    kernel_v = np.array([[0, 0, 0], [0, -1.0, 0], [0, 1.0, 0]])
    dst1 = np.abs(cv2.filter2D(img_f, -1, kernel_h))
    dst2 = np.abs(cv2.filter2D(img_f, -1, kernel_v))
    # Upstream casts sums in [0, 510] directly to uint8, which wraps values
    # above 255 on common platforms. The uint16 step keeps this behavior
    # and makes the cast well defined.
    gradient = (dst1 + dst2).astype(np.uint16).astype(np.uint8)
    return gradient


def binarization(org, grad_min):
    grey = cv2.cvtColor(org, cv2.COLOR_BGR2GRAY)
    grad = gray_to_gradient(grey)  # get RoI with high gradient
    _, binary = cv2.threshold(grad, grad_min, 255, cv2.THRESH_BINARY)  # enhance the RoI
    # Upstream passes the tuple (3, 3) as kernel (a 2 x 1 structuring element)
    # The stubs require an array kernel; OpenCV converts the tuple at runtime
    morph = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, (3, 3))  # ty: ignore[no-matching-overload]  # remove noises
    return morph


# File utils
def corners2json(compos, img_shape):
    output = {"img_shape": img_shape, "segments": []}

    for compo in compos:
        c = {
            "id": compo.id,
            "class": compo.category,
            "subclass": compo.subcategory,
        }
        (
            c["column_min"],
            c["row_min"],
            c["column_max"],
            c["row_max"],
        ) = compo.put_bbox()
        c["width"] = compo.width
        c["height"] = compo.height
        output["segments"].append(c)
    return output


# Bbox
class Bbox:
    def __init__(self, col_min, row_min, col_max, row_max):
        self.col_min = col_min
        self.row_min = row_min
        self.col_max = col_max
        self.row_max = row_max

        self.width = self.col_max - self.col_min
        self.height = self.row_max - self.row_min
        self.box_area = self.width * self.height

    def init_bound(self):
        self.width = self.col_max - self.col_min
        self.height = self.row_max - self.row_min
        self.box_area = self.width * self.height

    def put_bbox(self):
        return self.col_min, self.row_min, self.col_max, self.row_max

    def bbox_resize(self, resize_ratio):
        self.col_min = int(self.col_min * resize_ratio)
        self.row_min = int(self.row_min * resize_ratio)
        self.col_max = int(self.col_max * resize_ratio)
        self.row_max = int(self.row_max * resize_ratio)
        self.init_bound()
        return self

    def bbox_relation_nms(self, bbox_b, bias=(0, 0)):
        """
        Calculate the relation between two rectangles by nms
        :return: -1 : a in b
          0  : a, b are not intersected
          1  : b in a
          2  : a, b are intersected
        """
        boxes_a = np.array([self.put_bbox()], dtype=np.int64)
        boxes_b = np.array([bbox_b.put_bbox()], dtype=np.int64)
        return int(relation_nms(boxes_a, boxes_b, bias)[0, 0])

    def bbox_cvt_relative_position(self, col_min_base, row_min_base):
        """
        Convert to relative position based on base coordinator
        """
        self.col_min += col_min_base
        self.col_max += col_min_base
        self.row_min += row_min_base
        self.row_max += row_min_base

    def bbox_merge(self, bbox_b):
        """
        Merge two intersected bboxes
        """
        col_min_a, row_min_a, col_max_a, row_max_a = self.put_bbox()
        col_min_b, row_min_b, col_max_b, row_max_b = bbox_b.put_bbox()
        col_min = min(col_min_a, col_min_b)
        col_max = max(col_max_a, col_max_b)
        row_min = min(row_min_a, row_min_b)
        row_max = max(row_max_a, row_max_b)
        new_bbox = Bbox(col_min, row_min, col_max, row_max)
        return new_bbox


def relation_nms(boxes_a, boxes_b, bias=(0, 0)):
    """
    Vectorized ``Bbox.bbox_relation_nms`` between all pairs of boxes.

    Args:
        boxes_a: Boxes (n, 4) as (column_min, row_min, column_max, row_max)
        boxes_b: Boxes (m, 4) as (column_min, row_min, column_max, row_max)
        bias: (column bias, row bias) added on all sides of both boxes

    Returns:
        Relations (n, m): -1 = a in b, 0 = not intersected, 1 = b in a,
        2 = intersected
    """
    a = np.asarray(boxes_a, dtype=np.int64)[:, None, :]
    b = np.asarray(boxes_b, dtype=np.int64)[None, :, :]
    bias_col, bias_row = bias
    col_min_s = np.maximum(a[..., 0] - bias_col, b[..., 0] - bias_col)
    row_min_s = np.maximum(a[..., 1] - bias_row, b[..., 1] - bias_row)
    col_max_s = np.minimum(a[..., 2] + bias_col, b[..., 2] + bias_col)
    row_max_s = np.minimum(a[..., 3] + bias_row, b[..., 3] + bias_row)
    inter = np.maximum(0, col_max_s - col_min_s) * np.maximum(0, row_max_s - row_min_s)
    area_a = (a[..., 2] - a[..., 0]) * (a[..., 3] - a[..., 1])
    area_b = (b[..., 2] - b[..., 0]) * (b[..., 3] - b[..., 1])
    # Zero areas give inf or nan, as in the scalar upstream code
    with np.errstate(divide="ignore", invalid="ignore"):
        iou = inter / (area_a + area_b - inter)
        ioa = inter / area_a
        iob = inter / area_b

    relation = np.where((iou >= 0.02) | (iob > 0.2) | (ioa > 0.2), 2, 0)
    relation = np.where(iob >= 1, 1, relation)
    relation = np.where(ioa >= 1, -1, relation)
    relation = np.where((iou == 0) & (ioa == 0) & (iob == 0), 0, relation)
    return relation


# Component
def cvt_compos_relative_pos(compos, col_min_base, row_min_base):
    for compo in compos:
        compo.compo_relative_position(col_min_base, row_min_base)


def compos_update(compos, org_shape):
    for i, compo in enumerate(compos):
        # start from 1, id 0 is background
        compo.compo_update(i + 1, org_shape)

    return compos


def region_boundary(region, col_offset=0, row_offset=0):
    """
    Get the bounding boundary of a region.

    Args:
        region: Boolean mask of the region inside its bounding rectangle
        col_offset: Column of the rectangle's top-left pixel
        row_offset: Row of the rectangle's top-left pixel

    Returns:
        boundary: [top, bottom, left, right], each sorted by its first value
        -> top, bottom: [column_index, min/max row border] for each column
        -> left, right: [row_index, min/max column border] for each row
    """
    n_rows, n_cols = region.shape
    cols = np.flatnonzero(region.any(axis=0))
    rows = np.flatnonzero(region.any(axis=1))
    region_cols = region[:, cols]
    region_rows = region[rows]
    top = region_cols.argmax(axis=0)
    bottom = n_rows - 1 - region_cols[::-1].argmax(axis=0)
    left = region_rows.argmax(axis=1)
    right = n_cols - 1 - region_rows[:, ::-1].argmax(axis=1)

    cols = cols + col_offset
    rows = rows + row_offset
    return [
        np.column_stack((cols, top + row_offset)).tolist(),
        np.column_stack((cols, bottom + row_offset)).tolist(),
        np.column_stack((rows, left + col_offset)).tolist(),
        np.column_stack((rows, right + col_offset)).tolist(),
    ]


class Component:
    def __init__(self, region, image_shape, col_offset=0, row_offset=0):
        """
        Args:
            region: Boolean mask of the connected region inside its bounding
                rectangle
            image_shape: Shape of the image the region belongs to
            col_offset: Column of the rectangle's top-left pixel
            row_offset: Row of the rectangle's top-left pixel
        """
        self.id = None
        self.boundary = region_boundary(region, col_offset, row_offset)
        self.bbox = self.compo_get_bbox()
        self.bbox_area = self.bbox.box_area

        self.width = len(self.boundary[0])
        self.height = len(self.boundary[2])
        self.image_shape = image_shape
        self.area = self.width * self.height

        self.category = "Component"
        self.subcategory = None

        self.rect_ = None
        self.line_ = None
        self.redundant = False

    def compo_update(self, id, org_shape):
        self.id = id
        self.image_shape = org_shape
        self.width = self.bbox.width
        self.height = self.bbox.height
        self.bbox_area = self.bbox.box_area
        self.area = self.width * self.height

    def put_bbox(self):
        return self.bbox.put_bbox()

    def resize(self, resize_ratio):
        self.bbox.bbox_resize(resize_ratio)
        self.compo_update(self.id, self.image_shape)
        return self

    def compo_get_bbox(self):
        """
        Get the top left and bottom right points of boundary
        :return: corners: [(top_left, bottom_right)]
                            -> top_left: (column_min, row_min)
                            -> bottom_right: (column_max, row_max)
        """

        col_min, row_min = (
            int(min(self.boundary[0][0][0], self.boundary[1][-1][0])),
            int(min(self.boundary[2][0][0], self.boundary[3][-1][0])),
        )
        col_max, row_max = (
            int(max(self.boundary[0][0][0], self.boundary[1][-1][0])),
            int(max(self.boundary[2][0][0], self.boundary[3][-1][0])),
        )
        bbox = Bbox(col_min, row_min, col_max, row_max)
        return bbox

    def compo_is_rectangle(self, min_rec_evenness, max_dent_ratio):
        """
        detect if an object is rectangle by evenness and dent of each border
        """
        dent_direction = [1, -1, 1, -1]  # direction for convex

        flat = 0
        parameter = 0
        for n, border in enumerate(self.boundary):
            parameter += len(border)
            # dent detection
            pit = 0  # length of pit
            depth = 0  # the degree of surface changing
            if n <= 1:
                adj_side = max(
                    len(self.boundary[2]), len(self.boundary[3])
                )  # get maximum length of adjacent side
            else:
                adj_side = max(len(self.boundary[0]), len(self.boundary[1]))

            # -> up, bottom: (column_index, min/max row border)
            # -> left, right: (row_index, min/max column border) detect range of each row
            abnm = 0
            for i in range(int(3 + len(border) * 0.02), len(border) - 1):
                # calculate gradient
                difference = border[i][1] - border[i + 1][1]
                # the degree of surface changing
                depth += difference
                # ignore noise at the start of each direction
                if i / len(border) < 0.08 and (dent_direction[n] * difference) / adj_side > 0.5:
                    depth = 0  # reset

                # if the change of the surface is too large, count it as part of abnormal change
                if abs(depth) / adj_side > 0.3:
                    abnm += 1  # count the size of the abnm
                    # if the abnm is too big, the shape should not be a rectangle
                    if abnm / len(border) > 0.1:
                        self.rect_ = False
                        return False
                    continue
                else:
                    # reset the abnm if the depth back to normal
                    abnm = 0

                # if sunken and the surface changing is large, then counted as pit
                if dent_direction[n] * depth < 0 and abs(depth) / adj_side > 0.15:
                    pit += 1
                    continue

                # if the surface is not changing to a pit and the gradient is zero, then count it as flat
                if abs(depth) < 1 + adj_side * 0.015:
                    flat += 1
            # if the pit is too big, the shape should not be a rectangle
            if pit / len(border) > max_dent_ratio:
                self.rect_ = False
                return False
        # ignore text and irregular shape
        if self.height / self.image_shape[0] > 0.3:
            min_rec_evenness = 0.85
        if (flat / parameter) < min_rec_evenness:
            self.rect_ = False
            return False
        self.rect_ = True
        return True

    def compo_is_line(self, min_line_thickness):
        """
        Check this object is line by checking its boundary
        :param min_line_thickness:
        :return: Boolean
        """
        top, bottom, left, right = (np.asarray(border)[:, 1] for border in self.boundary)
        # horizontally
        slim = np.count_nonzero(np.abs(bottom - top) <= min_line_thickness)
        if slim / len(self.boundary[0]) > 0.93:
            self.line_ = True
            return True
        # vertically
        slim = np.count_nonzero(np.abs(left - right) <= min_line_thickness)
        if slim / len(self.boundary[2]) > 0.93:
            self.line_ = True
            return True
        self.line_ = False
        return False

    def compo_relation(self, compo_b, bias=(0, 0)):
        """
        :return: -1 : a in b
                 0  : a, b are not intersected
                 1  : b in a
                 2  : a, b are identical or intersected
        """
        return self.bbox.bbox_relation_nms(compo_b.bbox, bias)

    def compo_relative_position(self, col_min_base, row_min_base):
        """
        Convert to relative position based on base coordinator
        """
        self.bbox.bbox_cvt_relative_position(col_min_base, row_min_base)

    def compo_merge(self, compo_b):
        self.bbox = self.bbox.bbox_merge(compo_b.bbox)
        self.compo_update(self.id, self.image_shape)

    def compo_clipping(self, img, pad=0):
        (column_min, row_min, column_max, row_max) = self.put_bbox()
        column_min = max(column_min - pad, 0)
        column_max = min(column_max + pad, img.shape[1])
        row_min = max(row_min - pad, 0)
        row_max = min(row_max + pad, img.shape[0])
        clip = img[row_min:row_max, column_min:column_max]
        return clip


# Detection


def merge_intersected_compos(compos):
    changed = True
    while changed:
        changed = False
        temp_set = []
        temp_boxes = np.empty((len(compos), 4), dtype=np.int64)
        for compo_a in compos:
            if temp_set:
                relation = relation_nms(
                    np.array([compo_a.put_bbox()]), temp_boxes[: len(temp_set)]
                )[0]
                intersected = np.flatnonzero(relation == 2)
                if intersected.size > 0:
                    # Merge into the first intersected compo, as upstream
                    k = int(intersected[0])
                    temp_set[k].compo_merge(compo_a)
                    temp_boxes[k] = temp_set[k].put_bbox()
                    changed = True
                    continue
            temp_boxes[len(temp_set)] = compo_a.put_bbox()
            temp_set.append(compo_a)
        compos = temp_set.copy()
    return compos


def rm_contained_compos_not_in_block(compos):
    """
    remove all components contained by others that are not Block
    """
    if len(compos) < 2:
        return list(compos)
    boxes = np.array([compo.put_bbox() for compo in compos], dtype=np.int64)
    not_block = np.array([compo.category != "Block" for compo in compos])
    i, j = np.triu_indices(len(compos), k=1)
    relation = relation_nms(boxes, boxes)[i, j]
    marked = np.zeros(len(compos), dtype=bool)
    marked[i[(relation == -1) & not_block[j]]] = True
    marked[j[(relation == 1) & not_block[i]]] = True
    return [compo for compo, is_marked in zip(compos, marked, strict=True) if not is_marked]


def _valid_line_rows(binary, min_line_length_ratio):
    """
    Rows that upstream ``is_valid_line`` accepts: the foreground covers more
    than ``min_line_length_ratio`` of the width and no gap between two
    foreground pixels is longer than 5 pixels.
    """
    width = binary.shape[1]
    foreground = binary > 0
    valid = np.count_nonzero(foreground, axis=1) / width > min_line_length_ratio
    for i in np.flatnonzero(valid):
        columns = np.flatnonzero(foreground[i])
        if np.any(np.diff(columns) > 6):
            valid[i] = False
    return valid


def rm_line(binary, max_line_thickness, min_line_length_ratio):
    height = binary.shape[0]
    # Rows are only cleared after they were tested, so validity can be
    # computed for all rows up front
    valid_rows = _valid_line_rows(binary, min_line_length_ratio)

    start_row, end_row = -1, -1
    check_line = False
    check_gap = False
    for i in range(height):
        if valid_rows[i]:
            # new start: if it is checking a new line, mark this row as start
            if not check_line:
                start_row = i
                check_line = True
        else:
            # end the line
            if check_line:
                # thin enough to be a line, then start checking gap
                if i - start_row < max_line_thickness:
                    end_row = i
                    check_gap = True
                else:
                    start_row, end_row = -1, -1
                check_line = False
        # check gap
        if check_gap and i - end_row > max_line_thickness:
            binary[start_row:end_row] = 0
            start_row, end_row = -1, -1
            check_line = False
            check_gap = False

    if (check_line and (height - start_row) < max_line_thickness) or check_gap:
        binary[start_row:end_row] = 0

    return binary


def compo_filter(compos, min_area, img_shape):
    max_height = img_shape[0] * 0.8
    compos_new = []
    for compo in compos:
        if compo.area < min_area:
            continue
        if compo.height > max_height:
            continue
        ratio_h = compo.width / compo.height
        ratio_w = compo.height / compo.width
        if (
            ratio_h > 50
            or ratio_w > 40
            or (min(compo.height, compo.width) < 8 and max(ratio_h, ratio_w) > 10)
        ):
            continue
        compos_new.append(compo)
    return compos_new


def is_block(clip, thread):
    """
    Block is a rectangle border enclosing a group of compos (consider it as a wireframe)
    Check if a compo is block by checking if the inner side of its border is blank
    """
    side = 4  # scan 4 lines inner forward each border
    # top border - scan top down
    blank_count = 0
    for i in range(1, 5):
        if int(clip[side + i].sum()) / 255 > thread * clip.shape[1]:
            blank_count += 1
    if blank_count > 2:
        return False
    # left border - scan left to right
    blank_count = 0
    for i in range(1, 5):
        if int(clip[:, side + i].sum()) / 255 > thread * clip.shape[0]:
            blank_count += 1
    if blank_count > 2:
        return False

    side = -4
    # bottom border - scan bottom up
    blank_count = 0
    for i in range(-1, -5, -1):
        if int(clip[side + i].sum()) / 255 > thread * clip.shape[1]:
            blank_count += 1
    if blank_count > 2:
        return False
    # right border - scan right to left
    blank_count = 0
    for i in range(-1, -5, -1):
        if int(clip[:, side + i].sum()) / 255 > thread * clip.shape[0]:
            blank_count += 1
    if blank_count > 2:
        return False
    return True


def compo_block_recognition(binary, compos, block_side_length=0.15):
    height, width = binary.shape
    for compo in compos:
        if compo.height / height > block_side_length and compo.width / width > block_side_length:
            clip = compo.compo_clipping(binary)
            if is_block(clip, thread=0.15):
                compo.category = "Block"
    return compos


def _flood_fill_region(img, mask, row, col, diff, min_area):
    """
    Flood-fill from a seed pixel and return the new region.

    Filled pixels are marked in ``mask`` (value 1), so later seeds inside the
    region are skipped, also when the region is too small.

    Returns:
        (region, column offset, row offset), where region is a boolean mask
        inside the bounding rectangle of the filled pixels, or None if the
        region has fewer than ``min_area`` pixels
    """
    # The stubs reject newVal=None, which OpenCV accepts together with FLOODFILL_MASK_ONLY
    area, _, _, (x, y, w, h) = cv2.floodFill(  # ty: ignore[no-matching-overload]
        img, mask, (col, row), None, diff, diff, _FLOOD_FILL_FLAGS
    )
    if area == 0:
        return None
    rect = mask[y + 1 : y + 1 + h, x + 1 : x + 1 + w]
    region = rect == _NEW_REGION
    rect[region] = 1
    if area < min_area:
        return None
    return region, x, y


def component_detection(binary, min_obj_area, step_h=5, step_v=2):
    """
    Detect connected foreground regions in a binary image.

    Seeds lie on a grid with row step ``step_h`` and column step ``step_v``.
    Every other seed row is shifted by one column, as upstream.

    Args:
        binary: Binary image from pre-processing
        min_obj_area: Regions with fewer pixels are ignored
        step_h: Row step of the seed grid
        step_v: Column step of the seed grid

    Returns:
        Components of the connected regions
    """
    mask = np.zeros((binary.shape[0] + 2, binary.shape[1] + 2), dtype=np.uint8)
    compos_all = []
    row, column = binary.shape[0], binary.shape[1]

    seed_grid = np.zeros(binary.shape, dtype=bool)
    for i in range(0, row, step_h):
        seed_grid[i, i % 2 :: step_v] = True
    seeds = np.flatnonzero(seed_grid & (binary == 255))

    for seed in seeds.tolist():
        i, j = divmod(seed, column)
        # Upstream checks mask[i, j] (no offset); a filled seed pixel
        # (mask[i + 1, j + 1]) would give an empty flood fill
        if mask[i, j] != 0 or mask[i + 1, j + 1] != 0:
            continue
        filled = _flood_fill_region(binary, mask, i, j, 0, min_obj_area)
        if filled is None:
            continue
        region, col_offset, row_offset = filled
        component = Component(region, binary.shape, col_offset, row_offset)
        # ignore small area
        if component.width <= 3 or component.height <= 3:
            continue
        compos_all.append(component)

    return compos_all


def nested_components_detection(
    grey,
    grad_thresh,
    line_thickness,
    min_rec_evenness,
    max_dent_ratio,
    step_h=10,
    step_v=10,
):
    """
    :param grad_thresh:
    :param step_h:
    :param step_v:
    :param line_thickness:
    :param max_dent_ratio:
    :param min_rec_evenness:
    :param grey: grey-scale of original image
    :return: corners: list of [(top_left, bottom_right)]
                        -> top_left: (column_min, row_min)
                        -> bottom_right: (column_max, row_max)
    """
    compos = []
    mask = np.zeros((grey.shape[0] + 2, grey.shape[1] + 2), dtype=np.uint8)

    row, column = grey.shape[0], grey.shape[1]
    for x in range(0, row, step_h):
        for y in range(0, column, step_v):
            # Upstream checks mask[x, y] (no offset); a filled seed pixel
            # (mask[x + 1, y + 1]) would give an empty flood fill
            if mask[x, y] != 0 or mask[x + 1, y + 1] != 0:
                continue
            # flood fill algorithm to get background (layout block);
            # ignore small regions
            filled = _flood_fill_region(grey, mask, x, y, grad_thresh, 500)
            if filled is None:
                continue
            region, col_offset, row_offset = filled
            compo = Component(region, grey.shape, col_offset, row_offset)

            if compo.height < 30:
                continue

            if compo.area / (row * column) > 0.9:
                continue
            elif compo.area / (row * column) > 0.7:
                compo.redundant = True

            # get the boundary of this region
            # ignore lines
            if compo.compo_is_line(line_thickness):
                continue
            # ignore non-rectangle as blocks must be rectangular
            if not compo.compo_is_rectangle(min_rec_evenness, max_dent_ratio):
                continue
            compos.append(compo)
    return compos


def nesting_inspection(
    grey,
    compos,
    ffl_block,
    line_thickness,
    min_rec_evenness,
    max_dent_ratio,
):
    """
    Inspect all big compos through block division by flood-fill
    :param max_dent_ratio:
    :param min_rec_evenness:
    :param line_thickness:
    :param grey:
    :param compos:
    :param ffl_block: gradient threshold for flood-fill
    :return: nesting compos
    """
    nesting_compos = []
    for i, compo in enumerate(compos):
        if compo.height > 50:
            replace = False
            clip_grey = compo.compo_clipping(grey)
            n_compos = nested_components_detection(
                clip_grey,
                grad_thresh=ffl_block,
                line_thickness=line_thickness,
                min_rec_evenness=min_rec_evenness,
                max_dent_ratio=max_dent_ratio,
            )
            cvt_compos_relative_pos(n_compos, compo.bbox.col_min, compo.bbox.row_min)

            for n_compo in n_compos:
                if n_compo.redundant:
                    compos[i] = n_compo
                    replace = True
                    break
            if not replace:
                nesting_compos += n_compos
    return nesting_compos
