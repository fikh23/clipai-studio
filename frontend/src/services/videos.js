import api from './api'

export const uploadVideo = async (file, onProgress) => {
  const formData = new FormData()
  formData.append('file', file)

  const response = await api.post('/videos/upload', formData, {
    timeout: 0,
    headers: {
      'Content-Type': 'multipart/form-data',
    },
    onUploadProgress: (event) => {
      if (event.total && onProgress) {
        const percent = Math.round(
          (event.loaded * 100) / event.total
        )
        onProgress(percent)
      }
    },
  })

  return response.data
}

export const startVideoProcessing = async (videoId) => {
  const response = await api.post(`/videos/${videoId}/process`)
  return response.data
}

export const getVideoProgress = async (videoId) => {
  const response = await api.get(`/videos/${videoId}/progress`)
  return response.data
}
