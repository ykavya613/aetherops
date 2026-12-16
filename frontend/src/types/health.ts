export interface ServiceStatus {
  status: string
  configured?: boolean
  enabled?: boolean
  mode?: string
  model?: string
  detail?: string
  [key: string]: unknown
}

export interface HealthResponse {
  status: string
  service: string
  phase: number
  timestamp: string
  backend: ServiceStatus
  database: ServiceStatus
  memory: ServiceStatus
  groq: ServiceStatus
}
