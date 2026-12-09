export const MAX_BYTES = 5 * 1024 * 1024
export const ALLOWED_TYPES = ['image/png', 'image/jpeg', 'image/webp']
export const MIN_SIZE = {
  desktop: { width: 1280, height: 800 },
  mobile: { width: 390, height: 844 }
}

export function validateUrl (text) {
  const value = (text || '').trim()
  if (!value) return 'Enter a URL.'
  let url
  try {
    url = new URL(value)
  } catch {
    return 'The URL is not valid. Example: https://www.example.com'
  }
  if (url.protocol !== 'http:' && url.protocol !== 'https:') return 'The URL must start with http:// or https://.'
  if (!url.hostname) return 'The URL has no host name.'
  return null
}

export function validateFileMeta (file) {
  if (!file) return 'Choose an image file.'
  if (!ALLOWED_TYPES.includes(file.type)) return 'Unsupported file type. Use PNG, JPEG, or WebP.'
  if (file.size > MAX_BYTES) return `The file is too large (${(file.size / 1048576).toFixed(1)} MB). Maximum is 5 MB.`
  if (file.size === 0) return 'The file is empty.'
  return null
}

export function validateDimensions ({ width, height }, guiType) {
  const min = MIN_SIZE[guiType]
  if (!min) return `Unknown GUI type: ${guiType}`
  if (width < min.width || height < min.height) {
    return `The image is ${width} x ${height} pixels. The minimum for ${guiType} is ${min.width} x ${min.height} pixels.`
  }
  return null
}

export function readFileAsDataUrl (file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(reader.result)
    reader.onerror = () => reject(new Error('The file could not be read.'))
    reader.readAsDataURL(file)
  })
}

/** Load a data URL into an Image to read the natural size. */
export function readImageSize (dataUrl) {
  return new Promise((resolve, reject) => {
    const img = new Image()
    img.onload = () => resolve({ width: img.naturalWidth, height: img.naturalHeight })
    img.onerror = () => reject(new Error('The file is not a readable image.'))
    img.src = dataUrl
  })
}

/** Full image check. Resolves to { error, dataUrl, width, height }. */
export async function checkImageFile (file, guiType) {
  const metaError = validateFileMeta(file)
  if (metaError) return { error: metaError }
  try {
    const dataUrl = await readFileAsDataUrl(file)
    const size = await readImageSize(dataUrl)
    return { error: validateDimensions(size, guiType), dataUrl, ...size }
  } catch (e) {
    return { error: e.message }
  }
}
