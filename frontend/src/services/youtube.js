import api from './api'

export const inspectYoutubeVideo = async (url) => {
  const response = await api.post('/videos/youtube/inspect', { url })
  return response.data
}
