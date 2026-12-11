export type ScanStatus = 'DISEASE_DETECTED' | 'HEALTHY' | 'UNCERTAIN' | 'UNSUPPORTED'

export interface Disease {
  name: string
  description: string
  symptoms: string[]
  causes: string[]
  treatment: string[]
  prevention: string[]
  careTips: string[]
}

export interface ScanResponse {
  cropName: string | null
  disease: Disease | null
  scanStatus: ScanStatus
  healthy: boolean
  imageUrl: string
  createdAt: string
}

export interface ScanHistoryItem {
  id: number
  title: string
  status: ScanStatus
  createdAt: string
}