
export const MAX_IMAGE_SIZE = 2 * 1024 * 1024 // 2 MB

const ALLOWED_TYPES = ['image/jpeg', 'image/png']

const ALLOWED_EXTENSIONS = ['.jpg', '.jpeg', '.png']

export interface ImageValidationResult {
  valid: boolean
  message: string
}

// Validate file selection, size, extension and MIME type
export function validateImageFile(
  file: File | null | undefined,
): ImageValidationResult {

  if (!file) {
    return {
      valid: false,
      message: 'Please select a leaf image.',
    }
  }

  if (file.size === 0) {
    return {
      valid: false,
      message: 'The selected image is empty.',
    }
  }

  if (file.size > MAX_IMAGE_SIZE) {
    return {
      valid: false,
      message: 'Image must be 2 MB or smaller.',
    }
  }

  const extension = file.name
    .slice(file.name.lastIndexOf('.'))
    .toLowerCase()

  if (!ALLOWED_EXTENSIONS.includes(extension)) {
    return {
      valid: false,
      message: 'Only JPG and PNG images are supported.',
    }
  }

  if (!ALLOWED_TYPES.includes(file.type)) {
    return {
      valid: false,
      message: 'Invalid image format. Please select a JPG or PNG image.',
    }
  }

  return {
    valid: true,
    message: '',
  }
}

// Validate whether the browser can actually decode the image
export function validateImageReadable(
  file: File,
): Promise<ImageValidationResult> {

  return new Promise((resolve) => {
    const image = new Image()
    const objectUrl = URL.createObjectURL(file)

    image.onload = () => {
      URL.revokeObjectURL(objectUrl)

      resolve({
        valid: true,
        message: '',
      })
    }

    image.onerror = () => {
      URL.revokeObjectURL(objectUrl)

      resolve({
        valid: false,
        message: 'This image is corrupted or cannot be opened.',
      })
    }

    image.src = objectUrl
  })
}
