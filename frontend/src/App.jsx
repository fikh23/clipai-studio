import { useCallback, useEffect, useRef, useState } from 'react'
import {
  LayoutDashboard,
  FolderOpen,
  Scissors,
  Settings,
  HelpCircle,
  Bell,
  Search,
  Plus,
  Upload,
  Play,
  Video,
  Sparkles,
  ChevronRight,
  Menu,
  X,
  LogOut,
  RefreshCw,
  Clock3,
  CheckCircle2,
  AlertCircle,
  LoaderCircle,
} from 'lucide-react'

import Auth from './Auth'
import {
  getCurrentUser,
  logoutUser,
} from './services/auth'
import {
  uploadVideo,
  startVideoProcessing,
  getVideoProgress,
} from './services/videos'
import { getDashboardStats } from './services/dashboard'
import { inspectYoutubeVideo } from './services/youtube'
import MyVideos from './MyVideos'

function App() {
  const [user, setUser] = useState(null)
  const [checkingAuth, setCheckingAuth] = useState(true)
  const [activePage, setActivePage] = useState('dashboard')
  const [sidebarOpen, setSidebarOpen] = useState(false)

  const [dashboardStats, setDashboardStats] = useState(null)
  const [dashboardLoading, setDashboardLoading] = useState(false)
  const [dashboardError, setDashboardError] = useState('')

  const [uploading, setUploading] = useState(false)
  const [uploadProgress, setUploadProgress] = useState(0)
  const [uploadMessage, setUploadMessage] = useState('')
  const [uploadError, setUploadError] = useState('')

  const [processingVideoId, setProcessingVideoId] = useState(null)
  const [actionError, setActionError] = useState('')

  const [youtubeUrl, setYoutubeUrl] = useState('')
  const [youtubeInfo, setYoutubeInfo] = useState(null)
  const [youtubeLoading, setYoutubeLoading] = useState(false)
  const [youtubeError, setYoutubeError] = useState('')

  const fileInputRef = useRef(null)

  useEffect(() => {
    const handleEscape = (event) => {
      if (event.key === 'Escape') setSidebarOpen(false)
    }

    window.addEventListener('keydown', handleEscape)
    return () => window.removeEventListener('keydown', handleEscape)
  }, [])

  const loadUser = async () => {
    const currentUser = await getCurrentUser()
    setUser(currentUser)
  }

  const loadDashboard = useCallback(async (showLoading = false) => {
    if (showLoading) setDashboardLoading(true)

    try {
      const data = await getDashboardStats()
      setDashboardStats(data)
      setDashboardError('')
      return data
    } catch (error) {
      setDashboardError(
        error.response?.data?.detail || 'Gagal mengambil data Dashboard.'
      )
      return null
    } finally {
      if (showLoading) setDashboardLoading(false)
    }
  }, [])

  useEffect(() => {
    const checkAuth = async () => {
      const token = localStorage.getItem('access_token')

      if (!token) {
        setCheckingAuth(false)
        return
      }

      try {
        await loadUser()
      } catch {
        logoutUser()
        setUser(null)
      } finally {
        setCheckingAuth(false)
      }
    }

    checkAuth()
  }, [])

  useEffect(() => {
    if (!user) return

    loadDashboard(true)
  }, [user, loadDashboard])

  const hasProcessingVideos =
    dashboardStats?.recent_videos?.some(
      (video) => video.status === 'processing'
    ) ?? false

  useEffect(() => {
    if (!user || !hasProcessingVideos) return

    const interval = setInterval(() => {
      loadDashboard(false)
    }, 3000)

    return () => clearInterval(interval)
  }, [user, hasProcessingVideos, loadDashboard])


  const handleYoutubeInspect = async (event) => {
    event.preventDefault()
    setYoutubeError('')
    setYoutubeInfo(null)

    if (!youtubeUrl.trim()) {
      setYoutubeError('Masukkan link YouTube terlebih dahulu.')
      return
    }

    setYoutubeLoading(true)

    try {
      const result = await inspectYoutubeVideo(youtubeUrl.trim())
      setYoutubeInfo(result)
    } catch (error) {
      setYoutubeError(
        error.response?.data?.detail ||
        'Gagal memeriksa link YouTube. Silakan coba lagi.'
      )
    } finally {
      setYoutubeLoading(false)
    }
  }

  const handleVideoUpload = async (event) => {
    const file = event.target.files?.[0]
    if (!file) return

    setUploadMessage('')
    setUploadError('')
    setActionError('')

    const allowedExtensions = ['.mp4', '.mov', '.mkv', '.webm']
    const extension = file.name.slice(file.name.lastIndexOf('.')).toLowerCase()
    const maxSize = 5 * 1024 * 1024 * 1024

    if (!allowedExtensions.includes(extension)) {
      setUploadError('Format tidak didukung. Gunakan MP4, MOV, MKV, atau WEBM.')
      event.target.value = ''
      return
    }

    if (file.size > maxSize) {
      setUploadError('Ukuran video melebihi batas maksimal 5 GB.')
      event.target.value = ''
      return
    }

    if (file.size === 0) {
      setUploadError('File video kosong atau tidak valid.')
      event.target.value = ''
      return
    }

    setUploading(true)
    setUploadProgress(0)

    try {
      const result = await uploadVideo(file, setUploadProgress)
      const videoId = result.video?.id

      if (!videoId) {
        throw new Error('Upload berhasil, tetapi ID video tidak ditemukan.')
      }

      setUploadMessage('Video berhasil diunggah. Memulai pemrosesan AI...')
      await loadDashboard(false)

      setProcessingVideoId(videoId)

      try {
        await startVideoProcessing(videoId)
        setUploadMessage('Video berhasil diunggah dan pemrosesan AI dimulai.')
      } catch (error) {
        if (error.response?.status === 409) {
          setUploadMessage('Video sudah berada dalam proses pemrosesan.')
        } else {
          throw error
        }
      }

      await loadDashboard(false)
    } catch (error) {
      setUploadError(
        error.response?.data?.detail ||
        error.message ||
        'Upload atau pemrosesan gagal. Periksa koneksi dan server backend.'
      )
    } finally {
      setUploading(false)
      setUploadProgress(0)

      if (fileInputRef.current) {
        fileInputRef.current.value = ''
      }
    }
  }

  const handleStartProcessing = async (videoId) => {
    setActionError('')
    setProcessingVideoId(videoId)

    try {
      await startVideoProcessing(videoId)
      await loadDashboard(false)
    } catch (error) {
      setActionError(
        error.response?.data?.detail || 'Gagal memulai pemrosesan video.'
      )
    } finally {
      setProcessingVideoId(null)
    }
  }

  const handleRefresh = async () => {
    await loadDashboard(true)
  }

  const handleLogout = () => {
    logoutUser()
    setUser(null)
    setDashboardStats(null)
  }

  if (checkingAuth) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#09090f] text-white">
        <div className="text-center">
          <LoaderCircle className="mx-auto mb-4 animate-spin text-violet-500" size={36} />
          <p className="text-sm text-gray-400">Memeriksa sesi pengguna...</p>
        </div>
      </div>
    )
  }

  if (!user) {
    return <Auth onLogin={loadUser} />
  }

  const initials = (user.full_name || user.email || 'U')
    .split(' ')
    .map((part) => part[0])
    .join('')
    .slice(0, 2)
    .toUpperCase()

  const statusLabels = {
    uploaded: 'Menunggu',
    created: 'Dibuat',
    processing: 'Diproses',
    completed: 'Selesai',
    failed: 'Gagal',
  }

  const formatDate = (date) => {
    if (!date) return '-'

    return new Date(date).toLocaleDateString('id-ID', {
      day: 'numeric',
      month: 'short',
      year: 'numeric',
    })
  }

  const formatDuration = (seconds) => {
    if (!seconds) return '0 detik'

    const minutes = Math.floor(seconds / 60)
    const remainingSeconds = Math.floor(seconds % 60)

    return minutes > 0
      ? `${minutes} menit ${remainingSeconds} detik`
      : `${remainingSeconds} detik`
  }

  const renderStatus = (status) => {
    const colors = {
      completed: 'bg-emerald-500/10 text-emerald-400',
      failed: 'bg-red-500/10 text-red-400',
      processing: 'bg-violet-500/10 text-violet-300',
      uploaded: 'bg-amber-500/10 text-amber-400',
      created: 'bg-gray-500/10 text-gray-400',
    }

    return (
      <span className={`w-fit rounded-full px-3 py-1 text-xs ${colors[status] || colors.created}`}>
        {statusLabels[status] || status}
      </span>
    )
  }

  return (
    <div className="min-h-screen bg-[#09090f] text-white">
      {sidebarOpen && (
        <button
          type="button"
          aria-label="Tutup menu navigasi"
          onClick={() => setSidebarOpen(false)}
          className="fixed inset-0 z-30 cursor-default bg-black/60 backdrop-blur-[2px]"
        />
      )}

      <aside
        id="app-sidebar"
        className={`fixed inset-y-0 left-0 z-40 flex w-72 max-w-[85vw] flex-col overflow-y-auto border-r border-white/10 bg-[#0d0d16] p-6 shadow-2xl transition-transform duration-300 ease-in-out ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
        aria-hidden={!sidebarOpen}
      >
        <div className="mb-10 flex items-center justify-between gap-3">
          <div className="flex min-w-0 items-center gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-violet-600">
            <Scissors size={22} />
          </div>
          <div>
            <h1 className="text-lg font-bold tracking-tight">ClipAI Studio</h1>
            <p className="text-xs text-gray-500">AI Video Clipping</p>
          </div>
          </div>
          <button
            type="button"
            onClick={() => setSidebarOpen(false)}
            aria-label="Tutup sidebar"
            className="rounded-lg p-2 text-gray-400 transition hover:bg-white/10 hover:text-white"
          >
            <X size={20} />
          </button>
        </div>

        <p className="mb-4 text-xs font-semibold uppercase tracking-widest text-gray-500">
          Workspace
        </p>

        <nav className="space-y-2">
          <button
            type="button"
            onClick={() => {
              setActivePage('dashboard')
              setSidebarOpen(false)
            }}
            className={`flex w-full items-center gap-3 rounded-xl px-4 py-3 text-left text-sm font-medium transition ${
              activePage === 'dashboard'
                ? 'bg-violet-600/15 text-violet-300'
                : 'text-gray-400 hover:bg-white/5 hover:text-white'
            }`}
          >
            <LayoutDashboard size={19} /> Dashboard
          </button>
          <a
            href="#recent-projects"
            onClick={() => setSidebarOpen(false)}
            className="flex items-center gap-3 rounded-xl px-4 py-3 text-sm text-gray-400 transition hover:bg-white/5 hover:text-white"
          >
            <FolderOpen size={19} /> My Projects
          </a>
          <button
            type="button"
            onClick={() => {
              setActivePage('videos')
              setSidebarOpen(false)
            }}
            className={`flex w-full items-center gap-3 rounded-xl px-4 py-3 text-left text-sm font-medium transition ${
              activePage === 'videos'
                ? 'bg-violet-600/15 text-violet-300'
                : 'text-gray-400 hover:bg-white/5 hover:text-white'
            }`}
          >
            <Scissors size={19} /> My Videos
          </button>
        </nav>

        <div className="mb-4 mt-10 text-xs font-semibold uppercase tracking-widest text-gray-500">
          Preferences
        </div>

        <nav className="space-y-2">
          <a href="#" className="flex items-center gap-3 rounded-xl px-4 py-3 text-sm text-gray-400 hover:bg-white/5">
            <Settings size={19} /> Settings
          </a>
          <a href="#" className="flex items-center gap-3 rounded-xl px-4 py-3 text-sm text-gray-400 hover:bg-white/5">
            <HelpCircle size={19} /> Help Center
          </a>
        </nav>

        <div className="mb-4 mt-auto rounded-2xl border border-violet-500/20 bg-violet-500/10 p-4">
          <Sparkles className="mb-3 text-violet-400" size={22} />
          <h3 className="text-sm font-semibold">AI Studio</h3>
          <p className="mt-2 text-xs leading-5 text-gray-400">
            Ubah video panjang menjadi konten pendek secara otomatis.
          </p>
        </div>

        <div className="flex items-center gap-3 border-t border-white/10 pt-5">
          <div className="flex h-10 w-10 items-center justify-center rounded-full bg-violet-600 font-bold">
            {initials}
          </div>
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-medium">{user.full_name}</p>
            <p className="truncate text-xs text-gray-500">{user.email}</p>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            title="Logout"
            className="rounded-lg p-2 text-gray-400 transition hover:bg-red-500/10 hover:text-red-400"
          >
            <LogOut size={18} />
          </button>
        </div>
      </aside>

      <main className="min-h-screen min-w-0 w-full">
        <header className="sticky top-0 z-20 flex min-h-20 items-center justify-between gap-3 border-b border-white/10 bg-[#09090f]/95 px-4 py-3 backdrop-blur-xl sm:px-6 md:px-10">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setSidebarOpen((current) => !current)}
              aria-label={sidebarOpen ? 'Tutup menu navigasi' : 'Buka menu navigasi'}
              aria-expanded={sidebarOpen}
              aria-controls="app-sidebar"
              className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-white/10 bg-white/5 text-gray-200 transition hover:border-violet-500/40 hover:bg-violet-500/10 hover:text-white focus:outline-none focus:ring-2 focus:ring-violet-500"
            >
              {sidebarOpen ? <X size={22} /> : <Menu size={24} />}
            </button>
            <div>
              <p className="text-xs text-gray-500 sm:text-sm">Workspace / {activePage === "videos" ? "My Videos" : "Overview"}</p>
              <h2 className="text-xl font-semibold sm:text-2xl">{activePage === "videos" ? "My Videos" : "Dashboard"}</h2>
            </div>
          </div>

          <div className="flex items-center gap-4">
            <button className="hidden items-center gap-2 rounded-xl border border-white/10 px-4 py-2 text-sm text-gray-400 sm:flex">
              <Search size={16} /> Search
            </button>
            <button className="relative rounded-xl border border-white/10 p-2.5 text-gray-400">
              <Bell size={19} />
              {hasProcessingVideos && (
                <span className="absolute right-2 top-2 h-2 w-2 animate-pulse rounded-full bg-violet-500" />
              )}
            </button>
            <div className="flex items-center">
              <div className="flex h-9 w-9 items-center justify-center rounded-full bg-violet-600 font-semibold">
                {initials}
              </div>
            </div>
          </div>
        </header>

        <div className="mx-auto w-full max-w-7xl min-w-0 space-y-6 p-4 sm:space-y-8 sm:p-6 md:p-10">
          {activePage === 'dashboard' && (
            <>
          <section className="flex flex-col justify-between gap-5 md:flex-row md:items-center">
            <div>
              <h1 className="text-3xl font-bold tracking-tight">
                Welcome back, {user.full_name?.split(' ')[0] || 'User'}! 👋
              </h1>
              <p className="mt-2 text-sm text-gray-400">
                Kelola proyek dan buat klip video menarik dengan AI.
              </p>
            </div>
            <button
              onClick={() => fileInputRef.current?.click()}
              disabled={uploading}
              className="flex items-center justify-center gap-2 rounded-xl bg-violet-600 px-5 py-3 text-sm font-semibold shadow-lg shadow-violet-900/30 transition hover:bg-violet-500 disabled:opacity-50"
            >
              <Plus size={18} /> New Project
            </button>
          </section>

          <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 sm:gap-5 xl:grid-cols-3">
            {[
              {
                label: 'Total Projects',
                value: dashboardStats?.total_projects ?? 0,
                icon: FolderOpen,
              },
              {
                label: 'Videos Uploaded',
                value: dashboardStats?.total_videos ?? 0,
                icon: Video,
              },
              {
                label: 'Clips Generated',
                value: dashboardStats?.total_clips ?? 0,
                icon: Scissors,
              },
            ].map((item) => {
              const Icon = item.icon

              return (
                <div key={item.label} className="min-w-0 rounded-2xl border border-white/10 bg-[#11111c] p-4 transition hover:border-violet-500/30 sm:p-5">
                  <div className="flex items-center justify-between">
                    <p className="text-sm text-gray-400">{item.label}</p>
                    <div className="rounded-xl bg-violet-500/10 p-2.5 text-violet-400">
                      <Icon size={19} />
                    </div>
                  </div>
                  <p className="mt-5 text-3xl font-bold">
                    {dashboardLoading ? '...' : item.value}
                  </p>
                  <p className="mt-2 text-xs text-gray-500">Data dari database</p>
                </div>
              )
            })}
          </section>

          {dashboardError && (
            <p className="text-sm text-red-400">{dashboardError}</p>
          )}


          <section className="rounded-3xl border border-red-500/20 bg-[#11111c] p-5 sm:p-6">
            <div className="mb-5 flex items-center gap-3">
              <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-red-500/10 text-red-400">
                <Video size={23} />
              </div>
              <div>
                <h2 className="font-semibold">Import dari YouTube</h2>
                <p className="text-xs text-gray-500">
                  Masukkan link untuk memeriksa informasi video.
                </p>
              </div>
            </div>

            <form onSubmit={handleYoutubeInspect} className="flex flex-col gap-3 sm:flex-row">
              <input
                type="url"
                value={youtubeUrl}
                onChange={(event) => {
                  setYoutubeUrl(event.target.value)
                  setYoutubeInfo(null)
                  setYoutubeError('')
                }}
                placeholder="https://www.youtube.com/watch?v=..."
                aria-label="Link video YouTube"
                className="min-w-0 flex-1 rounded-xl border border-white/10 bg-black/30 px-4 py-3 text-sm text-white outline-none placeholder:text-gray-600 focus:border-red-500/50"
              />
              <button
                type="submit"
                disabled={youtubeLoading}
                className="flex items-center justify-center gap-2 rounded-xl bg-red-600 px-5 py-3 text-sm font-semibold transition hover:bg-red-500 disabled:opacity-50"
              >
                {youtubeLoading
                  ? <LoaderCircle size={17} className="animate-spin" />
                  : <Search size={17} />}
                {youtubeLoading ? 'Memeriksa...' : 'Periksa Link'}
              </button>
            </form>

            {youtubeError && (
              <p className="mt-3 text-sm text-red-400">{youtubeError}</p>
            )}

            {youtubeInfo && (
              <>
              <div className="mt-5 grid gap-5 md:grid-cols-2">
                <div className="min-w-0">
                  <img
                    src={youtubeInfo.thumbnail_url}
                    alt="Thumbnail YouTube"
                    className="aspect-video w-full rounded-xl object-cover"
                  />
                  <h3 className="mt-3 break-words text-sm font-semibold">
                    {youtubeInfo.title}
                  </h3>
                  <p className="mt-1 text-xs text-gray-500">
                    Channel: {youtubeInfo.author_name}
                  </p>
                  <a
                    href={youtubeInfo.watch_url}
                    target="_blank"
                    rel="noreferrer"
                    className="mt-3 inline-block text-sm text-violet-400 hover:text-violet-300"
                  >
                    Buka di YouTube ↗
                  </a>
                </div>

                <div className="min-w-0">
                  <div className="aspect-video overflow-hidden rounded-xl bg-black">
                    <iframe
                      src={youtubeInfo.embed_url}
                      title={youtubeInfo.title || 'Preview YouTube'}
                      className="h-full w-full"
                      allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
                      referrerPolicy="strict-origin-when-cross-origin"
                      allowFullScreen
                    />
                  </div>
                  <p className="mt-3 text-xs leading-5 text-amber-300">
                    Preview video. Untuk pemrosesan AI, gunakan file sumber
                    yang kamu miliki atau memiliki izin untuk diproses.
                  </p>
                </div>
              </div>

              <div className="mt-5 rounded-2xl border border-violet-500/20 bg-violet-500/5 p-4">
                <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                  <div>
                    <h3 className="text-sm font-semibold text-white">
                      Siap membuat klip dari video ini?
                    </h3>
                    <p className="mt-1 text-xs leading-5 text-gray-400">
                      Pilih file sumber video yang kamu miliki atau berizin untuk diproses.
                      ClipAI Studio akan mencari hingga 5 momen terbaik secara otomatis.
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => fileInputRef.current?.click()}
                    disabled={uploading}
                    className="flex shrink-0 items-center justify-center gap-2 rounded-xl bg-violet-600 px-5 py-3 text-sm font-semibold transition hover:bg-violet-500 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    {uploading
                      ? <LoaderCircle size={17} className="animate-spin" />
                      : <Scissors size={17} />}
                    {uploading ? 'Memproses...' : 'Buat 5 Klip Terbaik'}
                  </button>
                </div>
                {uploading && (
                  <div className="mt-4">
                    <div className="mb-2 flex justify-between text-xs text-gray-400">
                      <span>Mengunggah video sumber...</span>
                      <span>{uploadProgress}%</span>
                    </div>
                    <div className="h-2 overflow-hidden rounded-full bg-white/10">
                      <div
                        className="h-full rounded-full bg-violet-500 transition-all duration-300"
                        style={{ width: `${uploadProgress}%` }}
                      />
                    </div>
                  </div>
                )}
                {uploadMessage && (
                  <p className="mt-3 text-sm text-green-400">{uploadMessage}</p>
                )}
                {uploadError && (
                  <p className="mt-3 text-sm text-red-400">{uploadError}</p>
                )}
              </div>
              </>
            )}
          </section>

          <section className="overflow-hidden rounded-3xl border border-violet-500/20 bg-gradient-to-br from-violet-950/60 via-[#171329] to-[#11111c] p-7 md:p-10">
            <div className="grid items-center gap-8 md:grid-cols-2">
              <div>
                <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-violet-400/20 bg-violet-400/10 px-3 py-1.5 text-xs text-violet-300">
                  <Sparkles size={14} /> AI Powered Video Editing
                </div>
                <h2 className="max-w-lg text-3xl font-bold leading-tight md:text-4xl">
                  Turn Long Videos Into <span className="text-violet-400">Viral Clips.</span>
                </h2>
                <p className="mt-4 max-w-md text-sm leading-6 text-gray-400">
                  Upload video panjang Anda. Biarkan AI menemukan momen terbaik,
                  membuat subtitle, dan menghasilkan klip vertikal secara otomatis.
                </p>

                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".mp4,.mov,.mkv,.webm,video/mp4,video/quicktime,video/x-matroska,video/webm"
                  className="hidden"
                  onChange={handleVideoUpload}
                />

                <button
                  onClick={() => fileInputRef.current?.click()}
                  disabled={uploading}
                  className="mt-7 flex items-center gap-2 rounded-xl bg-violet-600 px-5 py-3 text-sm font-semibold transition hover:bg-violet-500 disabled:cursor-not-allowed disabled:opacity-60"
                >
                  <Upload size={18} />
                  {uploading ? 'Uploading...' : 'Upload Your Video'}
                </button>

                {uploading && (
                  <div className="mt-5 max-w-md">
                    <div className="mb-2 flex justify-between text-xs text-gray-400">
                      <span>Mengupload video...</span>
                      <span>{uploadProgress}%</span>
                    </div>
                    <div className="h-2 overflow-hidden rounded-full bg-white/10">
                      <div
                        className="h-full rounded-full bg-violet-500 transition-all duration-300"
                        style={{ width: `${uploadProgress}%` }}
                      />
                    </div>
                  </div>
                )}

                {uploadMessage && (
                  <p className="mt-4 text-sm text-green-400">{uploadMessage}</p>
                )}

                {uploadError && (
                  <p className="mt-4 max-w-md text-sm text-red-400">{uploadError}</p>
                )}
              </div>

              <div className="relative flex min-h-56 items-center justify-center rounded-2xl border border-white/10 bg-black/30">
                <div className="flex h-20 w-20 items-center justify-center rounded-full bg-violet-600/20 text-violet-300">
                  <Play size={36} fill="currentColor" />
                </div>
                <div className="absolute bottom-5 left-5 right-5 flex justify-between text-xs text-gray-500">
                  <span>AI Video Clipping</span>
                  <span>9:16 Format</span>
                </div>
              </div>
            </div>
          </section>

          <section id="recent-videos">
            <div className="mb-5 flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
              <div>
                <h2 className="text-xl font-semibold">Recent Videos</h2>
                <p className="mt-1 text-sm text-gray-500">
                  Pantau proses upload dan pembuatan klip AI.
                </p>
              </div>
              <button
                onClick={handleRefresh}
                disabled={dashboardLoading}
                className="flex items-center gap-2 text-sm text-violet-400 hover:text-violet-300 disabled:opacity-50"
              >
                <RefreshCw size={15} className={dashboardLoading ? 'animate-spin' : ''} />
                Refresh
              </button>
            </div>

            <div className="space-y-4">
              {dashboardLoading && !dashboardStats ? (
                <div className="rounded-2xl border border-white/10 bg-[#11111c] p-6 text-sm text-gray-400">
                  Memuat video...
                </div>
              ) : dashboardStats?.recent_videos?.length > 0 ? (
                dashboardStats.recent_videos.map((video) => {
                  const progress = Math.min(100, Math.max(0, video.progress || 0))
                  const isProcessing = video.status === 'processing'
                  const isCompleted = video.status === 'completed'
                  const isFailed = video.status === 'failed'

                  return (
                    <div
                      key={video.id}
                      className="rounded-2xl border border-white/10 bg-[#11111c] p-5"
                    >
                      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-start">
                        <div className="flex min-w-0 items-start gap-4">
                          <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-violet-500/10 text-violet-400">
                            <Video size={22} />
                          </div>
                          <div className="min-w-0">
                            <h3 className="break-words text-sm font-medium">
                              {video.filename}
                            </h3>
                            <p className="mt-1 text-xs text-gray-500">
                              Video #{video.id} · {formatDate(video.created_at)}
                            </p>
                            <div className="mt-3 flex flex-wrap items-center gap-2">
                              {renderStatus(video.status)}
                              {video.total_clips > 0 && (
                                <span className="text-xs text-gray-400">
                                  {video.completed_clips || 0}/{video.total_clips} klip
                                </span>
                              )}
                            </div>
                          </div>
                        </div>

                        <div className="flex shrink-0 items-center gap-2">
                          {(video.status === 'uploaded' || isFailed) && (
                            <button
                              onClick={() => handleStartProcessing(video.id)}
                              disabled={processingVideoId === video.id}
                              className="flex items-center gap-2 rounded-lg bg-violet-600 px-3 py-2 text-xs font-semibold transition hover:bg-violet-500 disabled:opacity-50"
                            >
                              {processingVideoId === video.id ? (
                                <LoaderCircle size={14} className="animate-spin" />
                              ) : (
                                <Play size={14} />
                              )}
                              Proses Video
                            </button>
                          )}
                          {isProcessing && (
                            <span className="flex items-center gap-2 text-xs text-violet-300">
                              <LoaderCircle size={15} className="animate-spin" />
                              Sedang diproses
                            </span>
                          )}
                          {isCompleted && (
                            <CheckCircle2 size={20} className="text-emerald-400" />
                          )}
                          {isFailed && (
                            <AlertCircle size={20} className="text-red-400" />
                          )}
                        </div>
                      </div>

                      {(isProcessing || isCompleted || isFailed) && (
                        <div className="mt-5">
                          <div className="mb-2 flex flex-wrap items-center justify-between gap-2 text-xs">
                            <span className="text-gray-400">
                              {video.processing_stage || 'Menunggu pemrosesan'}
                            </span>
                            <span className="font-semibold text-violet-300">
                              {progress}%
                            </span>
                          </div>

                          <div className="h-2 overflow-hidden rounded-full bg-white/10">
                            <div
                              className={`h-full rounded-full transition-all duration-500 ${
                                isFailed ? 'bg-red-500' :
                                isCompleted ? 'bg-emerald-500' : 'bg-violet-500'
                              }`}
                              style={{ width: `${progress}%` }}
                            />
                          </div>

                          {video.total_clips > 0 && (
                            <p className="mt-2 text-xs text-gray-500">
                              Klip selesai: {video.completed_clips || 0} dari {video.total_clips}
                            </p>
                          )}

                          {video.error_message && (
                            <p className="mt-2 break-words text-xs text-red-400">
                              {video.error_message}
                            </p>
                          )}
                        </div>
                      )}

                      {video.status === 'uploaded' && (
                        <p className="mt-4 flex items-center gap-2 text-xs text-gray-500">
                          <Clock3 size={14} />
                          Video sudah diupload dan menunggu pemrosesan.
                        </p>
                      )}
                    </div>
                  )
                })
              ) : (
                <div className="rounded-2xl border border-white/10 bg-[#11111c] p-6 text-sm text-gray-400">
                  Belum ada video. Silakan upload video pertama Anda.
                </div>
              )}
            </div>

            {actionError && (
              <p className="mt-4 text-sm text-red-400">{actionError}</p>
            )}
          </section>

          <section id="recent-projects">
            <div className="mb-5 flex items-center justify-between">
              <div>
                <h2 className="text-xl font-semibold">Recent Projects</h2>
                <p className="mt-1 text-sm text-gray-500">
                  Aktivitas proyek terbaru Anda
                </p>
              </div>
              <button
                onClick={handleRefresh}
                className="flex items-center gap-1 text-sm text-violet-400 hover:text-violet-300"
              >
                View All <ChevronRight size={16} />
              </button>
            </div>

            <div className="overflow-hidden rounded-2xl border border-white/10 bg-[#11111c]">
              {dashboardLoading && !dashboardStats ? (
                <p className="p-6 text-sm text-gray-400">Memuat proyek...</p>
              ) : dashboardStats?.recent_projects?.length > 0 ? (
                dashboardStats.recent_projects.map((project) => (
                  <div
                    key={project.id}
                    className="flex flex-col justify-between gap-3 border-b border-white/5 p-5 last:border-0 sm:flex-row sm:items-center"
                  >
                    <div className="flex min-w-0 items-center gap-4">
                      <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-violet-500/10 text-violet-400">
                        <FolderOpen size={22} />
                      </div>
                      <div className="min-w-0">
                        <h3 className="truncate text-sm font-medium">
                          {project.name}
                        </h3>
                        <p className="mt-1 text-xs text-gray-500">
                          {formatDate(project.created_at)}
                        </p>
                      </div>
                    </div>
                    {renderStatus(project.status)}
                  </div>
                ))
              ) : (
                <p className="p-6 text-sm text-gray-400">
                  Belum ada proyek.
                </p>
              )}
            </div>
          </section>

            </>
          )}

          {activePage === 'videos' && <MyVideos />}

          <footer className="border-t border-white/10 py-6 text-center text-xs text-gray-600">
            © 2026 ClipAI Studio. AI-powered video clipping platform.
          </footer>
        </div>
      </main>
    </div>
  )
}

export default App
