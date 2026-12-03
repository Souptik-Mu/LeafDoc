const API_BASE_URL = 'http://localhost:8080/api'

export type ScanResult = {
  cropName: string | null
  disease: {
  name?: string
  description?: string
  symptoms?: string[]
  causes?: string[]
  treatment?: string[]
  prevention?: string[]
  careTips?: string[]
} | null
  scanStatus: string
  healthy: boolean
  imageUrl: string
  createdAt: string
}

export async function uploadLeafImage(
  image: File
): Promise<ScanResult> {
  const formData = new FormData()
  formData.append('image', image)

  const response = await fetch(`${API_BASE_URL}/scan`, {
    method: 'POST',
    credentials: 'include',
    body: formData,
  })

  if (!response.ok) {
    let message = 'Unable to analyse the leaf image.'

    try {
      const error = await response.json()
      message = error.message || error.error || message
    } catch {
      // Response may not contain JSON.
    }

    throw new Error(message)
  }

  return response.json()
}

export async function logout() {
  return new Request('/auth/logout', {
      method: 'POST',
  })
}
