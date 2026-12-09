import { useCallback, useEffect, useState } from 'react'
import {
  Film,
  Play,
  Download,
  Trash2,
  RefreshCw,
  LoaderCircle,
  X,
  Video,
  Clock3,
  Copy,
  Check,
  Sparkles, Pencil, Save,
} from 'lucide-react'

import api from './services/api'
import {
  getMyClips,
  downloadClip,
  deleteClip,
  generateClipContent,
  saveClipContent,
} from './services/clips'

function MyVideos() {
  const [clips, setClips] = useState([])
  const [thumbnailUrls, setThumbnailUrls] = useState({})
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [selectedClip, setSelectedClip] = useState(null)
  const [previewUrl, setPreviewUrl] = useState('')
  const [previewLoading, setPreviewLoading] = useState(false)
  const [actionLoading, setActionLoading] = useState(null)
  const [contentLoading, setContentLoading] = useState(null)
  const [copiedKey, setCopiedKey] = useState('')
  const [editingClipId, setEditingClipId] = useState(null)
  const [editForm, setEditForm] = useState({
    social_title: '',
    social_description: '',
    social_hashtags: '',
  })
  const [savingContent, setSavingContent] = useState(false)

  const loadClips = useCallback(async () => {
    setLoading(true)
    setError('')

    try {
      const data = await getMyClips()
      const clipList = data.clips || []
      setClips(clipList)

      const thumbnailEntries = await Promise.all(
        clipList.map(async (clip) => {
          try {
            const response = await api.get(
              `/clips/${clip.id}/thumbnail`,
              { responseType: 'blob' }
            )

            return [clip.id, URL.createObjectURL(response.data)]
          } catch (err) {
            console.error(`Thumbnail klip ${clip.id} gagal dimuat:`, err)
            return [clip.id, null]
          }
        })
      )

      setThumbnailUrls((previous) => {
        Object.values(previous).forEach((url) => {
          if (url) URL.revokeObjectURL(url)
        })

        return Object.fromEntries(thumbnailEntries)
      })
    } catch (err) {
      setError(
        err.response?.data?.detail || 'Gagal mengambil daftar klip.'
      )
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadClips()
  }, [loadClips])

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl)
    }
  }, [previewUrl])

  useEffect(() => {
    return () => {
      Object.values(thumbnailUrls).forEach((url) => {
        if (url) URL.revokeObjectURL(url)
      })
    }
  }, [thumbnailUrls])

  const handlePreview = async (clip) => {
    if (selectedClip?.id === clip.id && previewUrl) {
      setSelectedClip(null)
      setPreviewUrl('')
      return
    }

    setPreviewLoading(true)
    setError('')
    setSelectedClip(clip)
    setPreviewUrl('')

    try {
      const response = await api.get(
        `/clips/${clip.id}/preview`,
        { responseType: 'blob' }
      )

      setPreviewUrl(URL.createObjectURL(response.data))
    } catch (err) {
      setError(
        err.response?.data?.detail || 'Gagal memuat video preview.'
      )
      setSelectedClip(null)
    } finally {
      setPreviewLoading(false)
    }
  }

  const handleDownload = async (clipId) => {
    setActionLoading(clipId)
    setError('')

    try {
      await downloadClip(clipId)
    } catch (err) {
      setError(
        err.response?.data?.detail || 'Gagal mengunduh klip.'
      )
    } finally {
      setActionLoading(null)
    }
  }

  const handleDelete = async (clip) => {
    const confirmed = window.confirm(
      `Hapus klip "${clip.title}"? File video klip ini juga akan dihapus.`
    )

    if (!confirmed) return

    setActionLoading(clip.id)
    setError('')

    try {
      await deleteClip(clip.id)

      if (selectedClip?.id === clip.id) {
        setSelectedClip(null)
        setPreviewUrl('')
      }

      await loadClips()
    } catch (err) {
      setError(
        err.response?.data?.detail || 'Gagal menghapus klip.'
      )
    } finally {
      setActionLoading(null)
    }
  }

  const handleGenerateContent = async (clip) => {
    setContentLoading(clip.id)
    setError('')
    setNotice('')

    try {
      const result = await generateClipContent(clip.id)

      setClips((previous) =>
        previous.map((item) =>
          item.id === clip.id
            ? { ...item, ...result, has_content: true }
            : item
        )
      )

      setNotice(`Konten siap unggah untuk "${clip.title}" berhasil dibuat.`)
    } catch (err) {
      setError(
        err.response?.data?.detail || 'Gagal membuat konten siap unggah.'
      )
    } finally {
      setContentLoading(null)
    }
  }

  const handleStartEdit = (clip) => {
    setEditingClipId(clip.id)
    setEditForm({
      social_title: clip.social_title || '',
      social_description: clip.social_description || '',
      social_hashtags: clip.social_hashtags || '',
    })
    setError('')
    setNotice('')
  }

  const handleCancelEdit = () => {
    setEditingClipId(null)
    setEditForm({
      social_title: '',
      social_description: '',
      social_hashtags: '',
    })
  }

  const handleSaveContent = async (clip) => {
    if (
      !editForm.social_title.trim() ||
      !editForm.social_description.trim() ||
      !editForm.social_hashtags.trim()
    ) {
      setError('Judul, deskripsi, dan hashtag tidak boleh kosong.')
      return
    }

    setSavingContent(true)
    setError('')
    setNotice('')

    try {
      const result = await saveClipContent(clip.id, {
        social_title: editForm.social_title,
        social_description: editForm.social_description,
        social_hashtags: editForm.social_hashtags,
      })

      setClips((previous) =>
        previous.map((item) =>
          item.id === clip.id
            ? { ...item, ...result, has_content: true }
            : item
        )
      )

      setEditingClipId(null)
      setNotice('Perubahan konten berhasil disimpan.')
    } catch (err) {
      setError(
        err.response?.data?.detail || 'Gagal menyimpan perubahan konten.'
      )
    } finally {
      setSavingContent(false)
    }
  }

  const handleCopy = async (text, key) => {
    if (!text) return

    try {
      await navigator.clipboard.writeText(text)
      setCopiedKey(key)
      setNotice('Konten berhasil disalin.')

      window.setTimeout(() => {
        setCopiedKey((current) => current === key ? '' : current)
      }, 1800)
    } catch {
      setError('Gagal menyalin. Periksa izin clipboard browser.')
    }
  }

  const handleCopyAll = async (clip) => {
    const content = [
      clip.social_title,
      clip.social_description,
      clip.social_hashtags,
    ].filter(Boolean).join('\n\n')

    await handleCopy(content, `all-${clip.id}`)
  }

  const formatDuration = (seconds) => {
    const value = Math.floor(seconds || 0)
    const minutes = Math.floor(value / 60)
    const remaining = value % 60

    return `${minutes}:${String(remaining).padStart(2, '0')}`
  }

  const formatDate = (date) => {
    if (!date) return '-'

    return new Date(date).toLocaleDateString('id-ID', {
      day: 'numeric',
      month: 'short',
      year: 'numeric',
    })
  }

  const CopyButton = ({ text, copyKey, label = 'Salin' }) => (
    <button
      type="button"
      onClick={() => handleCopy(text, copyKey)}
      disabled={!text}
      className="flex shrink-0 items-center gap-1.5 rounded-lg border border-white/10 px-2.5 py-1.5 text-xs text-gray-300 transition hover:bg-white/10 disabled:opacity-40"
    >
      {copiedKey === copyKey ? <Check size={13} /> : <Copy size={13} />}
      {copiedKey === copyKey ? 'Tersalin' : label}
    </button>
  )

  return (
    <section id="my-videos" className="scroll-mt-8 space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-violet-500/10 p-3 text-violet-400">
            <Film size={22} />
          </div>
          <div>
            <h2 className="text-2xl font-bold">My Videos</h2>
            <p className="mt-1 text-sm text-gray-500">
              Semua klip hasil pemrosesan AI Anda.
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={loadClips}
          disabled={loading}
          className="flex items-center justify-center gap-2 rounded-xl border border-white/10 px-4 py-2.5 text-sm text-gray-300 transition hover:bg-white/5 disabled:opacity-50"
        >
          <RefreshCw size={16} className={loading ? 'animate-spin' : ''} />
          Refresh
        </button>
      </div>

      <div className="flex items-center gap-3 rounded-2xl border border-white/10 bg-[#11111c] p-5">
        <Video className="text-violet-400" size={22} />
        <div>
          <p className="text-2xl font-bold">{clips.length}</p>
          <p className="text-xs text-gray-500">Total klip tersimpan</p>
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-red-500/20 bg-red-500/10 p-4 text-sm text-red-400">
          {error}
        </div>
      )}

      {notice && (
        <div className="rounded-xl border border-emerald-500/20 bg-emerald-500/10 p-4 text-sm text-emerald-400">
          {notice}
        </div>
      )}

      {selectedClip && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/85 p-4 backdrop-blur-sm"
          onClick={() => {
            setSelectedClip(null)
            setPreviewUrl('')
          }}
        >
          <div
            className="flex max-h-[92vh] w-full max-w-3xl flex-col overflow-hidden rounded-2xl border border-violet-500/30 bg-[#11111c] shadow-2xl shadow-violet-950/30"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="flex items-center justify-between gap-3 border-b border-white/10 p-4 sm:p-5">
              <div className="min-w-0">
                <h3 className="truncate text-sm font-semibold text-white sm:text-base">
                  {selectedClip.title}
                </h3>
                <p className="mt-1 text-xs text-gray-500">
                  Preview klip · Subtitle karaoke
                </p>
              </div>

              <button
                type="button"
                onClick={() => {
                  setSelectedClip(null)
                  setPreviewUrl('')
                }}
                className="shrink-0 rounded-lg p-2 text-gray-400 transition hover:bg-white/10 hover:text-white"
                title="Tutup preview"
              >
                <X size={20} />
              </button>
            </div>

            <div className="flex min-h-48 flex-1 items-center justify-center overflow-auto bg-black p-3 sm:p-5">
              {previewLoading ? (
                <div className="flex items-center gap-3 text-sm text-gray-400">
                  <LoaderCircle className="animate-spin" />
                  Memuat video...
                </div>
              ) : previewUrl ? (
                <video
                  key={previewUrl}
                  src={previewUrl}
                  controls
                  autoPlay
                  playsInline
                  className="max-h-[72vh] max-w-full rounded-lg object-contain"
                />
              ) : null}
            </div>

            <div className="border-t border-white/10 px-4 py-3 text-center text-xs text-gray-500">
              Subtitle karaoke ditampilkan langsung dari video hasil render.
            </div>
          </div>
        </div>
      )}

      {loading ? (
        <div className="flex items-center justify-center gap-3 rounded-2xl border border-white/10 bg-[#11111c] p-10 text-sm text-gray-400">
          <LoaderCircle className="animate-spin" />
          Memuat daftar klip...
        </div>
      ) : clips.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-white/10 bg-[#11111c] p-10 text-center">
          <Film className="mx-auto mb-4 text-gray-600" size={36} />
          <h3 className="font-semibold">Belum ada klip</h3>
          <p className="mt-2 text-sm text-gray-500">
            Upload dan proses video untuk melihat hasil klip di sini.
          </p>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {clips.map((clip) => (
            <article
              key={clip.id}
              className="overflow-hidden rounded-2xl border border-white/10 bg-[#11111c] transition hover:border-violet-500/30"
            >
              <div className="group relative flex aspect-video items-center justify-center overflow-hidden bg-[#09090f]">
                {thumbnailUrls[clip.id] ? (
                  <img
                    src={thumbnailUrls[clip.id]}
                    alt={`Thumbnail ${clip.title}`}
                    className="h-full w-full object-cover transition duration-300 group-hover:scale-105"
                  />
                ) : (
                  <div className="flex h-full w-full items-center justify-center bg-gradient-to-br from-violet-950/50 to-[#09090f]">
                    <Film size={36} className="text-violet-400/50" />
                  </div>
                )}

                <button
                  type="button"
                  onClick={() => handlePreview(clip)}
                  className="absolute inset-0 flex items-center justify-center bg-black/20 transition hover:bg-black/40"
                  title="Putar preview"
                >
                  <span className="flex h-14 w-14 items-center justify-center rounded-full bg-violet-600 text-white shadow-lg transition group-hover:scale-110 hover:bg-violet-500">
                    <Play size={24} fill="currentColor" />
                  </span>
                </button>
              </div>

              <div className="space-y-4 p-5">
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <h3 className="break-words text-sm font-semibold">
                      {clip.title}
                    </h3>
                    <span className="shrink-0 rounded-full bg-emerald-500/10 px-2.5 py-1 text-xs text-emerald-400">
                      {clip.status === 'completed' ? 'Selesai' : clip.status}
                    </span>
                  </div>

                  <p className="mt-2 break-all text-xs text-gray-500">
                    {clip.video_filename || `Video #${clip.video_id}`}
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-4 text-xs text-gray-400">
                  <span className="flex items-center gap-1.5">
                    <Clock3 size={14} />
                    {formatDuration(clip.duration_seconds)}
                  </span>
                  <span>{formatDate(clip.created_at)}</span>
                </div>

                <div className="space-y-3 border-t border-white/10 pt-4">
                  <div className="flex items-center justify-between gap-2">
                    <h4 className="flex items-center gap-2 text-sm font-semibold text-violet-300">
                      <Sparkles size={16} />
                      Konten Siap Unggah
                    </h4>

                    <button
                      type="button"
                      onClick={() => handleGenerateContent(clip)}
                      disabled={contentLoading === clip.id || !clip.transcript_text}
                      title={
                        !clip.transcript_text
                          ? 'Transkrip belum tersedia pada klip lama'
                          : 'Buat ulang konten'
                      }
                      className="flex items-center gap-1.5 rounded-lg bg-violet-500/10 px-2.5 py-1.5 text-xs text-violet-300 transition hover:bg-violet-500/20 disabled:cursor-not-allowed disabled:opacity-40"
                    >
                      {contentLoading === clip.id ? (
                        <LoaderCircle size={13} className="animate-spin" />
                      ) : (
                        <RefreshCw size={13} />
                      )}
                      Buat ulang
                    </button>
                  </div>

                  {clip.has_content ? (
                    <>
                      {editingClipId === clip.id ? (
                        <div className="space-y-3">
                          <div className="space-y-1.5">
                            <label className="text-xs text-gray-400">Judul</label>
                            <input
                              value={editForm.social_title}
                              maxLength={200}
                              onChange={(event) => setEditForm((old) => ({
                                ...old,
                                social_title: event.target.value,
                              }))}
                              className="w-full rounded-lg border border-white/10 bg-black/30 p-3 text-sm text-white outline-none focus:border-violet-500"
                            />
                          </div>

                          <div className="space-y-1.5">
                            <label className="text-xs text-gray-400">Deskripsi</label>
                            <textarea
                              rows={5}
                              value={editForm.social_description}
                              onChange={(event) => setEditForm((old) => ({
                                ...old,
                                social_description: event.target.value,
                              }))}
                              className="w-full resize-y rounded-lg border border-white/10 bg-black/30 p-3 text-xs leading-relaxed text-white outline-none focus:border-violet-500"
                            />
                          </div>

                          <div className="space-y-1.5">
                            <label className="text-xs text-gray-400">Hashtag</label>
                            <textarea
                              rows={2}
                              value={editForm.social_hashtags}
                              onChange={(event) => setEditForm((old) => ({
                                ...old,
                                social_hashtags: event.target.value,
                              }))}
                              className="w-full resize-y rounded-lg border border-white/10 bg-black/30 p-3 text-xs text-violet-300 outline-none focus:border-violet-500"
                            />
                          </div>

                          <div className="grid grid-cols-2 gap-2">
                            <button
                              type="button"
                              onClick={() => handleSaveContent(clip)}
                              disabled={savingContent}
                              className="flex items-center justify-center gap-2 rounded-lg bg-violet-600 px-3 py-2.5 text-xs font-semibold text-white transition hover:bg-violet-500 disabled:opacity-50"
                            >
                              {savingContent ? (
                                <LoaderCircle size={14} className="animate-spin" />
                              ) : (
                                <Save size={14} />
                              )}
                              Simpan Perubahan
                            </button>
                            <button
                              type="button"
                              onClick={handleCancelEdit}
                              disabled={savingContent}
                              className="flex items-center justify-center gap-2 rounded-lg bg-white/5 px-3 py-2.5 text-xs text-gray-300 hover:bg-white/10 disabled:opacity-50"
                            >
                              <X size={14} />
                              Batal
                            </button>
                          </div>
                        </div>
                      ) : (
                        <>
                          <div className="space-y-1.5">
                            <div className="flex items-center justify-between gap-2">
                              <span className="text-xs text-gray-500">Judul</span>
                              <CopyButton text={clip.social_title} copyKey={`title-${clip.id}`} />
                            </div>
                            <p className="whitespace-pre-wrap break-words rounded-lg bg-black/20 p-3 text-sm text-gray-200">
                              {clip.social_title}
                            </p>
                          </div>

                          <div className="space-y-1.5">
                            <div className="flex items-center justify-between gap-2">
                              <span className="text-xs text-gray-500">Deskripsi</span>
                              <CopyButton text={clip.social_description} copyKey={`description-${clip.id}`} />
                            </div>
                            <p className="whitespace-pre-wrap break-words rounded-lg bg-black/20 p-3 text-xs leading-relaxed text-gray-300">
                              {clip.social_description}
                            </p>
                          </div>

                          <div className="space-y-1.5">
                            <div className="flex items-center justify-between gap-2">
                              <span className="text-xs text-gray-500">Hashtag</span>
                              <CopyButton text={clip.social_hashtags} copyKey={`hashtags-${clip.id}`} />
                            </div>
                            <p className="break-words rounded-lg bg-black/20 p-3 text-xs leading-relaxed text-violet-300">
                              {clip.social_hashtags}
                            </p>
                          </div>

                          <button
                            type="button"
                            onClick={() => handleStartEdit(clip)}
                            className="flex w-full items-center justify-center gap-2 rounded-lg border border-violet-500/30 bg-violet-500/10 px-3 py-2.5 text-xs font-semibold text-violet-300 transition hover:bg-violet-500/20"
                          >
                            <Pencil size={14} />
                            Edit Konten
                          </button>

                          <button
                            type="button"
                            onClick={() => handleCopyAll(clip)}
                            className="flex w-full items-center justify-center gap-2 rounded-lg bg-violet-600 px-3 py-2.5 text-xs font-semibold text-white transition hover:bg-violet-500"
                          >
                            {copiedKey === `all-${clip.id}` ? (
                              <Check size={14} />
                            ) : (
                              <Copy size={14} />
                            )}
                            {copiedKey === `all-${clip.id}` ? 'Berhasil Disalin' : 'Salin Semua Konten'}
                          </button>
                        </>
                      )}
                    </>
                  ) : (
                    <div className="rounded-lg border border-dashed border-white/10 bg-black/20 p-3 text-xs leading-relaxed text-gray-500">
                      {clip.transcript_text
                        ? 'Konten siap unggah belum dibuat. Tekan Buat ulang untuk membuatnya.'
                        : 'Klip ini dibuat sebelum fitur transkrip dan konten siap unggah tersedia. Klip baru akan mendapatkan konten secara otomatis.'}
                    </div>
                  )}
                </div>

                <div className="grid grid-cols-3 gap-2 border-t border-white/10 pt-4">
                  <button
                    type="button"
                    onClick={() => handlePreview(clip)}
                    disabled={previewLoading}
                    className="flex items-center justify-center gap-1.5 rounded-lg bg-violet-600/15 px-2 py-2.5 text-xs font-medium text-violet-300 transition hover:bg-violet-600/25 disabled:opacity-50"
                  >
                    <Play size={14} />
                    Preview
                  </button>

                  <button
                    type="button"
                    onClick={() => handleDownload(clip.id)}
                    disabled={actionLoading === clip.id}
                    className="flex items-center justify-center gap-1.5 rounded-lg bg-white/5 px-2 py-2.5 text-xs font-medium text-gray-300 transition hover:bg-white/10 disabled:opacity-50"
                  >
                    {actionLoading === clip.id ? (
                      <LoaderCircle size={14} className="animate-spin" />
                    ) : (
                      <Download size={14} />
                    )}
                    Download
                  </button>

                  <button
                    type="button"
                    onClick={() => handleDelete(clip)}
                    disabled={actionLoading === clip.id}
                    className="flex items-center justify-center gap-1.5 rounded-lg bg-red-500/10 px-2 py-2.5 text-xs font-medium text-red-400 transition hover:bg-red-500/20 disabled:opacity-50"
                  >
                    <Trash2 size={14} />
                    Hapus
                  </button>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  )
}

export default MyVideos
