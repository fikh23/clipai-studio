import { useState } from 'react'
import { Scissors, Mail, Lock, User, ArrowRight, Sparkles } from 'lucide-react'
import { loginUser, registerUser } from './services/auth'

function Auth({ onLogin }) {
  const [mode, setMode] = useState('login')
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const handleSubmit = async (event) => {
    event.preventDefault()
    setError('')
    setSuccess('')
    setLoading(true)

    try {
      if (mode === 'register') {
        await registerUser({
          full_name: fullName,
          email,
          password,
        })

        setSuccess('Registrasi berhasil. Silakan masuk.')
        setMode('login')
        setPassword('')
      } else {
        await loginUser(email, password)
        await onLogin()
      }
    } catch (err) {
      const detail = err.response?.data?.detail

      setError(
        typeof detail === 'string'
          ? detail
          : 'Terjadi kesalahan. Periksa data dan koneksi server.'
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-[#09090f] px-5 py-10 text-white">
      <div className="w-full max-w-md">
        <div className="mb-8 text-center">
          <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-violet-600 shadow-lg shadow-violet-900/30">
            <Scissors size={27} />
          </div>

          <h1 className="text-2xl font-bold tracking-tight">
            ClipAI Studio
          </h1>

          <p className="mt-2 text-sm text-gray-400">
            AI-powered automatic video clipping
          </p>
        </div>

        <section className="rounded-3xl border border-white/10 bg-[#11111c] p-7 shadow-2xl shadow-black/30 sm:p-9">
          <div className="mb-7">
            <div className="mb-3 flex items-center gap-2 text-xs font-medium text-violet-400">
              <Sparkles size={15} />
              YOUR AI VIDEO WORKSPACE
            </div>

            <h2 className="text-2xl font-bold">
              {mode === 'login' ? 'Welcome back' : 'Create account'}
            </h2>

            <p className="mt-2 text-sm text-gray-400">
              {mode === 'login'
                ? 'Masuk untuk melanjutkan proyek video Anda.'
                : 'Buat akun untuk mulai menggunakan ClipAI Studio.'}
            </p>
          </div>

          {error && (
            <div className="mb-5 rounded-xl border border-red-500/20 bg-red-500/10 px-4 py-3 text-sm text-red-400">
              {error}
            </div>
          )}

          {success && (
            <div className="mb-5 rounded-xl border border-emerald-500/20 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-400">
              {success}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-5">
            {mode === 'register' && (
              <div>
                <label className="mb-2 block text-sm text-gray-300">
                  Nama lengkap
                </label>
                <div className="flex items-center gap-3 rounded-xl border border-white/10 bg-[#09090f] px-4 focus-within:border-violet-500">
                  <User size={18} className="text-gray-500" />
                  <input
                    type="text"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Nama lengkap"
                    minLength={2}
                    maxLength={150}
                    required
                    className="w-full bg-transparent py-3.5 text-sm outline-none placeholder:text-gray-600"
                  />
                </div>
              </div>
            )}

            <div>
              <label className="mb-2 block text-sm text-gray-300">
                Email
              </label>
              <div className="flex items-center gap-3 rounded-xl border border-white/10 bg-[#09090f] px-4 focus-within:border-violet-500">
                <Mail size={18} className="text-gray-500" />
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="nama@email.com"
                  autoComplete="email"
                  required
                  className="w-full bg-transparent py-3.5 text-sm outline-none placeholder:text-gray-600"
                />
              </div>
            </div>

            <div>
              <label className="mb-2 block text-sm text-gray-300">
                Password
              </label>
              <div className="flex items-center gap-3 rounded-xl border border-white/10 bg-[#09090f] px-4 focus-within:border-violet-500">
                <Lock size={18} className="text-gray-500" />
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Minimal 8 karakter"
                  minLength={8}
                  maxLength={128}
                  autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
                  required
                  className="w-full bg-transparent py-3.5 text-sm outline-none placeholder:text-gray-600"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-violet-600 py-3.5 text-sm font-semibold transition hover:bg-violet-500 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {loading
                ? 'Memproses...'
                : mode === 'login'
                  ? 'Masuk'
                  : 'Buat Akun'}
              {!loading && <ArrowRight size={17} />}
            </button>
          </form>

          <div className="mt-7 border-t border-white/10 pt-6 text-center text-sm text-gray-400">
            {mode === 'login'
              ? 'Belum punya akun?'
              : 'Sudah punya akun?'}
            {' '}
            <button
              type="button"
              onClick={() => {
                setMode(mode === 'login' ? 'register' : 'login')
                setError('')
                setSuccess('')
              }}
              className="font-semibold text-violet-400 hover:text-violet-300"
            >
              {mode === 'login' ? 'Daftar sekarang' : 'Masuk'}
            </button>
          </div>
        </section>

        <p className="mt-7 text-center text-xs text-gray-600">
          © 2026 ClipAI Studio. All rights reserved.
        </p>
      </div>
    </main>
  )
}

export default Auth
