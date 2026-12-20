export type Source = 'observed' | 'numerical' | 'hybrid'

export interface FieldResponse {
  step: number
  source: Source
  bounds: {
    west: number
    east: number
    south: number
    north: number
  }
  shape: [number, number]
  temperatures: number[][] 
  elevation: number[][] 
}

