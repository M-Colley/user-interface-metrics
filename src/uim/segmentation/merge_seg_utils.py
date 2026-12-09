#!/usr/bin/env python

"""
Merge (Image and Text) segmentation utility functions of the UIED pipeline.

Based on Xie et al.'s Python implementation available at
https://github.com/MulongXie/UIED (Apache-2.0, see LICENSE).

Modified for UIM by Mark Colley, 2026: the pairwise intersections in
``refine_elements``, ``merge_text_line_to_paragraph``, and
``check_containment`` are computed with NumPy, and the OpenCV debug windows
were removed. The merged elements are unchanged.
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
# Merge (Image and Text) segmentation utility functions
# ----------------------------------------------------------------------------


class Element:
    def __init__(self, id, corner, category, subcategory=None, text_content=None):
        self.id = id
        self.category = category
        self.subcategory = subcategory
        self.col_min, self.row_min, self.col_max, self.row_max = corner
        self.width = self.col_max - self.col_min
        self.height = self.row_max - self.row_min
        self.area = self.width * self.height

        self.text_content = text_content
        self.parent_id = None
        self.children = []  # list of elements

    def init_bound(self):
        self.width = self.col_max - self.col_min
        self.height = self.row_max - self.row_min
        self.area = self.width * self.height

    def put_bbox(self):
        return self.col_min, self.row_min, self.col_max, self.row_max

    def wrap_info(self):
        info = {
            "id": self.id,
            "class": self.category,
            "subclass": self.subcategory,
            "height": self.height,
            "width": self.width,
            "position": {
                "column_min": self.col_min,
                "row_min": self.row_min,
                "column_max": self.col_max,
                "row_max": self.row_max,
            },
        }
        if self.text_content is not None:
            info["text_content"] = self.text_content
        if len(self.children) > 0:
            info["children"] = []
            for child in self.children:
                info["children"].append(child.id)
        if self.parent_id is not None:
            info["parent"] = self.parent_id
        return info

    def resize(self, resize_ratio):
        self.col_min = int(self.col_min * resize_ratio)
        self.row_min = int(self.row_min * resize_ratio)
        self.col_max = int(self.col_max * resize_ratio)
        self.row_max = int(self.row_max * resize_ratio)
        self.init_bound()
        return self

    def element_merge(self, element_b, new_element=False, new_category=None, new_id=None):
        col_min_a, row_min_a, col_max_a, row_max_a = self.put_bbox()
        col_min_b, row_min_b, col_max_b, row_max_b = element_b.put_bbox()
        new_corner = (
            min(col_min_a, col_min_b),
            min(row_min_a, row_min_b),
            max(col_max_a, col_max_b),
            max(row_max_a, row_max_b),
        )
        if element_b.text_content is not None:
            self.text_content = (
                element_b.text_content
                if self.text_content is None
                else self.text_content + "\n" + element_b.text_content
            )
        if new_element:
            return Element(new_id, new_corner, new_category)
        else:
            self.col_min, self.row_min, self.col_max, self.row_max = new_corner
            self.init_bound()

    def calc_intersection_area(self, element_b, bias=(0, 0)):
        boxes_a = np.array([self.put_bbox()], dtype=np.int64)
        boxes_b = np.array([element_b.put_bbox()], dtype=np.int64)
        inter = intersection_areas(boxes_a, boxes_b, bias)[0, 0]
        # Zero areas give inf or nan, as in the scalar upstream code
        with np.errstate(divide="ignore", invalid="ignore"):
            iou = inter / np.int64(self.area + element_b.area - inter)
            ioa = inter / np.int64(self.area)
            iob = inter / np.int64(element_b.area)

        return inter, iou, ioa, iob

    def element_relation(self, element_b, bias=(0, 0)):
        """
        @bias: (horizontal bias, vertical bias)
        :return: -1 : a in b
                 0  : a, b are not intersected
                 1  : b in a
                 2  : a, b are identical or intersected
        """
        return int(element_relations([self, element_b], bias)[0, 1])

    def visualize_element(self, img, color, line):
        loc = self.put_bbox()
        cv2.rectangle(img, loc[:2], loc[2:], color, line)


def intersection_areas(boxes_a, boxes_b, bias=(0, 0)):
    """
    Intersection areas of all pairs of boxes as in upstream
    ``Element.calc_intersection_area``: the bias extends the intersection
    towards the top-left only.

    Args:
        boxes_a: Boxes (n, 4) as (column_min, row_min, column_max, row_max)
        boxes_b: Boxes (m, 4) as (column_min, row_min, column_max, row_max)
        bias: (horizontal bias, vertical bias)

    Returns:
        Intersection areas (n, m)
    """
    a = np.asarray(boxes_a, dtype=np.int64)[:, None, :]
    b = np.asarray(boxes_b, dtype=np.int64)[None, :, :]
    col_min_s = np.maximum(a[..., 0], b[..., 0]) - bias[0]
    row_min_s = np.maximum(a[..., 1], b[..., 1]) - bias[1]
    col_max_s = np.minimum(a[..., 2], b[..., 2])
    row_max_s = np.minimum(a[..., 3], b[..., 3])
    return np.maximum(0, col_max_s - col_min_s) * np.maximum(0, row_max_s - row_min_s)


def _boxes_and_areas(elements):
    boxes = np.array([ele.put_bbox() for ele in elements], dtype=np.int64).reshape(-1, 4)
    areas = np.array([ele.area for ele in elements], dtype=np.int64)
    return boxes, areas


def element_relations(elements, bias=(0, 0)):
    """
    Vectorized ``Element.element_relation`` between all pairs of elements.

    Returns:
        Relations (n, n) of element i to element j: -1 = i in j,
        0 = not intersected, 1 = j in i, 2 = intersected
    """
    boxes, areas = _boxes_and_areas(elements)
    inter = intersection_areas(boxes, boxes, bias)
    with np.errstate(divide="ignore", invalid="ignore"):
        ioa = inter / areas[:, None]
        iob = inter / areas[None, :]
    relation = np.where(iob >= 1, 1, 2)
    relation = np.where(ioa >= 1, -1, relation)
    relation = np.where(ioa == 0, 0, relation)
    return relation


def show_elements(org_img, eles, line=1):
    color_map = {
        "Text": (0, 0, 255),
        "Component": (0, 255, 0),
        "Block": (0, 255, 0),
        "Text Content": (255, 0, 255),
    }
    img = org_img.copy()
    for ele in eles:
        color = color_map[ele.category]
        ele.visualize_element(img, color, line)
    return img


def save_elements(elements, img_shape):
    components = {"segments": [], "img_shape": img_shape}
    for ele in elements:
        c = ele.wrap_info()
        components["segments"].append(c)
    return components


def reassign_ids(elements):
    for i, element in enumerate(elements):
        element.id = i

    return elements


def refine_texts(texts, img_shape, max_height_ratio):
    refined_texts = []
    for text in texts:
        # remove potential noise
        if len(text.text_content) > 1 and text.height / img_shape[0] < max_height_ratio:
            refined_texts.append(text)
    return refined_texts


def merge_text_line_to_paragraph(elements, max_line_gap):
    texts = []
    non_texts = []
    for ele in elements:
        if ele.category == "Text":
            texts.append(ele)
        else:
            non_texts.append(ele)

    changed = True
    while changed:
        changed = False
        temp_set = []
        temp_boxes = np.empty((len(texts), 4), dtype=np.int64)
        for text_a in texts:
            if temp_set:
                inter = intersection_areas(
                    np.array([text_a.put_bbox()]),
                    temp_boxes[: len(temp_set)],
                    bias=(0, max_line_gap),
                )[0]
                intersected = np.flatnonzero(inter > 0)
                if intersected.size > 0:
                    # Merge into the first intersected line, as upstream
                    k = int(intersected[0])
                    temp_set[k].element_merge(text_a)
                    temp_boxes[k] = temp_set[k].put_bbox()
                    changed = True
                    continue
            temp_boxes[len(temp_set)] = text_a.put_bbox()
            temp_set.append(text_a)
        texts = temp_set.copy()
    return non_texts + texts


def refine_elements(compos, texts, intersection_bias=(2, 2), containment_ratio=0.8):
    """
    1. remove compos contained in text
    2. remove compos containing text area that's too large
    3. store text in a compo if it's contained by the compo as the compo's text child element
    """
    elements = []
    contained_texts = []
    compo_boxes, compo_areas = _boxes_and_areas(compos)
    text_boxes, text_areas = _boxes_and_areas(texts)
    inter = intersection_areas(compo_boxes, text_boxes, intersection_bias)
    with np.errstate(divide="ignore", invalid="ignore"):
        ioa = inter / compo_areas[:, None]
        iob = inter / text_areas[None, :]

    for k, compo in enumerate(compos):
        intersected = inter[k] > 0
        # the non-text is contained in a text compo: upstream stops at the first such text
        contained_in_text = np.flatnonzero(intersected & (ioa[k] >= containment_ratio))
        n_checked = int(contained_in_text[0]) if contained_in_text.size > 0 else len(texts)
        is_valid = contained_in_text.size == 0
        text_area = int(inter[k, :n_checked].sum())
        # the text is contained in the non-text compo
        if compo.category != "Block":
            contains_text = intersected[:n_checked] & (iob[k, :n_checked] >= containment_ratio)
            contained_texts.extend(texts[t] for t in np.flatnonzero(contains_text))
        # A compo without area is dropped (upstream divides by zero)
        if is_valid and compo.area > 0 and text_area / compo.area < containment_ratio:
            elements.append(compo)

    # elements += texts
    contained_ids = {id(text) for text in contained_texts}
    for text in texts:
        if id(text) not in contained_ids:
            elements.append(text)
    return elements


def check_containment(elements, bias=(2, 2)):
    new_elements = elements.copy()
    if len(new_elements) < 2:
        return new_elements
    relation = element_relations(new_elements, bias)
    # Apply in upstream order: pairs (i, j) with i < j, row by row
    for i, j in zip(*np.nonzero(np.triu((relation == -1) | (relation == 1), k=1)), strict=True):
        if relation[i, j] == -1:
            new_elements[j].children.append(new_elements[i])
            new_elements[i].parent_id = new_elements[j].id
        else:
            new_elements[i].children.append(new_elements[j])
            new_elements[j].parent_id = new_elements[i].id

    return new_elements


def remove_top_bar(elements, img_height):
    new_elements: list[Element] = []
    max_height: float = img_height * 0.04
    for ele in elements:
        if ele.row_min < 10 and ele.height < max_height:
            continue
        new_elements.append(ele)
    return new_elements
