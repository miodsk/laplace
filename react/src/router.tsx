import { createBrowserRouter } from 'react-router'
import RootLayout from './RootLayout'
import Home from './pages/Home'
import Thread from './pages/Thread'
import MCP from './pages/MCP'
import Skill from './pages/Skill'
import Memory from './pages/Memory'
import Knowledge from './pages/Knowledge'
import Documents from './pages/Documents'
import Live2D from './pages/Live2D.tsx'
const router = createBrowserRouter([
  {
    path: '/',
    Component: RootLayout,
    children: [
      { index: true, Component: Home },
      { path: 'thread', Component: Thread },
      { path: 'mcp', Component: MCP },
      { path: 'skill', Component: Skill },
        {path: 'live2D', Component: Live2D},
      { path: 'memory', Component: Memory },
      { path: 'knowledge', Component: Knowledge },
      { path: 'documents', Component: Documents },
    ],
  },
])

export default router
