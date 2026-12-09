import api from './api'

export const getMyClips = async () => {
  const response = await api.get('/clips/')
  return response.data
}

export const getClipPreviewUrl = (clipId) => {
  return `/api/v1/clips/${clipId}/preview`
}

export const downloadClip = async (clipId) => {
  const response = await api.get(`/clips/${clipId}/download`, {
    responseType: 'blob',
  })

  const blobUrl = window.URL.createObjectURL(response.data)
  const link = document.createElement('a')

  link.href = blobUrl
  link.download = `clip-${clipId}.mp4`

  document.body.appendChild(link)
  link.click()
  link.remove()

  window.URL.revokeObjectURL(blobUrl)
}

export const deleteClip = async (clipId) => {
  const response = await api.delete(`/clips/${clipId}`)
  return response.data
}

export const generateClipContent = async (clipId) => {
  const response = await api.post(`/clips/${clipId}/generate-content`)
  return response.data
}


export const saveClipContent = async (clipId, content) => {
  const response = await api.patch(`/clips/${clipId}/content`, content)
  return response.data
}
