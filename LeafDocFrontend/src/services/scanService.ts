const API_BASE_URL = 'http://localhost:8080/api'

export type ScanResult = {
  cropName?: string | null
  disease?: {
    name?: string
    description?: string
    symptoms?: string[]
    causes?: string[]
    treatment?: string[]
    prevention?: string[]
    careTips?: string[]
  } | null
  scanStatus?: string
  healthy?: boolean
  imageUrl?: string
  createdAt?: string
}

export async function analyseLeaf(image: File): Promise<ScanResult> {
  const formData = new FormData()
  formData.append('image', image)

  const response = await fetch(`${API_BASE_URL}/scan`, {
    method: 'POST',
    credentials: 'include',
    body: formData,
  })

  if (!response.ok) {
    let message = 'Unable to analyse this image. Please try another clear leaf photo.'
    try {
      const data = await response.json()
      message = data.message || data.error || message
    } catch {
      // The backend may return an empty error response.
    }
    throw new Error(message)
  }

  return response.json()
}
