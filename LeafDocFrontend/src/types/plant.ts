export interface PlantImage { id: number; imageUrl: string; createdAt: string }
export interface Plant { id: number; nickname: string; cropType: string; latestImage: PlantImage | null }
export interface CreatePlantRequest { nickname: string; cropName: string }