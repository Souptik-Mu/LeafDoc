
import { api } from './axios'
import type { Plant, PlantImage, CreatePlantRequest } from '../types/plant'

interface PageResponse<T> {
  content: T[]
  totalElements: number
  totalPages: number
  number: number
  size: number
  first: boolean
  last: boolean
}

export const plantApi = {
  getMyPlants: (page = 0, size = 100) =>
    api.get<PageResponse<Plant>>('/plants', {
      params: { page, size, sort: 'id,desc' },
    }).then(response => response.data),

  getPlant: (plantId: number) =>
    api.get<Plant>(`/plants/${plantId}`).then(response => response.data),

  createPlant: (data: CreatePlantRequest) =>
    api.post('/plants', data).then(() => undefined),

  renamePlant: (plantId: number, newNickname: string) =>
    api.patch<Plant>(`/plants/${plantId}`, newNickname, {
      headers: { 'Content-Type': 'text/plain' },
    }).then(response => response.data),

  deletePlant: (plantId: number) =>
    api.delete(`/plants/${plantId}`).then(() => undefined),

  getPlantImages: (plantId: number) =>
    api.get<PageResponse<PlantImage>>(`/plants/${plantId}/image`, {
      params: { page: 0, size: 100 },
    }).then(response => response.data),

  uploadPlantImage: (plantId: number, file: File) => {
    const form = new FormData()
    form.append('file', file)

    return api.post<PlantImage>(`/plants/${plantId}/image`, form)
      .then(response => response.data)
  },

  deletePlantImage: (plantId: number, imageId: number) =>
    api.delete(`/plants/${plantId}/image/${imageId}`).then(() => undefined),
}
