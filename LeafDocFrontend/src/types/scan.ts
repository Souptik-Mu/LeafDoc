export type ScanStatus = 'DISEASE_DETECTED' | 'HEALTHY' | 'UNCERTAIN' | 'UNSUPPORTED'
export type ConfidenceBand = 'HIGH' | 'MODERATE' | 'LOW'

export interface Disease {
  name: string
  description: string
  symptoms: string[]
  causes: string[]
  treatment: string[]
  prevention: string[]
  careTips: string[]
}

export interface RawPrediction {
  mlClassLabel: string
  confidenceScore: number
}

export interface DiagnosisCard {
  headline: string
  status: ScanStatus
  confidenceBand: ConfidenceBand
  confidencePercent: number
  urgency: string
  summary: string
  nextSteps: string[]
  alternatives: { displayName: string; percent: number }[]
  photoQuality: { rating: string; tips: string[] } | null
  details: {
    modelInfo: { modelName: string; modelVersion: string; inputSize: number } | null
    rawPredictions: RawPrediction[]
  } | null
}

export interface ScanResponse {
  cropName: string | null
  disease: Disease | null
  scanStatus: ScanStatus
  healthy: boolean
  imageUrl: string
  createdAt: string
  diagnosisCard?: DiagnosisCard | null
}

export interface ScanHistoryItem {
  id: number
  title: string
  status: ScanStatus
  createdAt: string
}
