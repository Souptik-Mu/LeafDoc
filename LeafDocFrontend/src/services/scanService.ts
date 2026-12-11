import { api } from '../api/axios'
import type { Page } from '../types/page'
import type { ScanHistoryItem, ScanResponse } from '../types/scan'

export const scanService = {
  async create(image: File): Promise<ScanResponse> {
    const form = new FormData()
    form.append('image', image) // the backend expects the part name "image"
    const res = await api.post<ScanResponse>('/scan', form)
    return res.data
  },

  async list(page = 0, size = 10): Promise<Page<ScanHistoryItem>> {
    const res = await api.get<Page<ScanHistoryItem>>('/scan', { params: { page, size } })
    return res.data
  },

  async get(id: number): Promise<ScanResponse> {
    const res = await api.get<ScanResponse>(`/scan/${id}`)
    return res.data
  },

  async remove(id: number): Promise<void> {
    await api.delete(`/scan/${id}`)
  },
}