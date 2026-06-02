import { create } from 'zustand'

interface Thread {
  id: string
  title: string | null
}

interface UserState {
  threadId: string | null
  threads: Thread[]
  setThreadId: (id: string | null) => void
  fetchThreads: () => Promise<void>
  deleteThread: (id: string) => Promise<void>
  updateThreadTitle: (id: string, title: string) => Promise<void>
}

export const useUserStore = create<UserState>()((set, get) => ({
  threadId: null,
  threads: [],
  setThreadId: (id) => set({ threadId: id }),
  fetchThreads: async () => {
    const res = await fetch('http://localhost:4002/threads')
    const data = await res.json()
    set({ threads: data.threads })
  },
  deleteThread: async (id) => {
    await fetch(`http://localhost:4002/threads/${id}`, { method: 'DELETE' })
    const { threadId, threads } = get()
    if (threadId === id) set({ threadId: null })
    set({ threads: threads.filter((t) => t.id !== id) })
  },
  updateThreadTitle: async (id, title) => {
    await fetch(`http://localhost:4002/threads/${id}/title`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title }),
    })
    const { threads } = get()
    set({ threads: threads.map((t) => t.id === id ? { ...t, title } : t) })
  },
}))
