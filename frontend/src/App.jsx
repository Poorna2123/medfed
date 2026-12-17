import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider } from './context/AuthContext'
import Navbar from './components/Navbar'
import Sidebar from './components/Sidebar'
import ProtectedRoute from './components/ProtectedRoute'

import Home from './pages/Home'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import Hospitals from './pages/Hospitals'
import Datasets from './pages/Datasets'
import Predictions from './pages/Predictions'
import FederatedTraining from './pages/FederatedTraining'
import Security from './pages/Security'
import Analytics from './pages/Analytics'
import Experiments from './pages/Experiments'
import AuditLogs from './pages/AuditLogs'
import Admin from './pages/Admin'
import About from './pages/About'

function AppLayout({ children }) {
  return (
    <div className="flex min-h-screen bg-slate-950">
      <Sidebar />
      <main className="flex-1 lg:ml-56 pt-[72px]">
        <div className="p-5 lg:p-6 max-w-screen-2xl mx-auto">
          {children}
        </div>
      </main>
    </div>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <div className="min-h-screen">
          <Navbar />

          <Routes>
            {/* Public */}
            <Route path="/" element={<Home />} />
            <Route path="/login" element={<Login />} />
            <Route path="/about" element={
              <AppLayout><About /></AppLayout>
            } />

            {/* Protected — any authenticated user */}
            <Route path="/dashboard" element={
              <ProtectedRoute>
                <AppLayout><Dashboard /></AppLayout>
              </ProtectedRoute>
            } />
            <Route path="/hospitals" element={
              <ProtectedRoute>
                <AppLayout><Hospitals /></AppLayout>
              </ProtectedRoute>
            } />
            <Route path="/datasets" element={
              <ProtectedRoute>
                <AppLayout><Datasets /></AppLayout>
              </ProtectedRoute>
            } />
            <Route path="/predictions" element={
              <ProtectedRoute>
                <AppLayout><Predictions /></AppLayout>
              </ProtectedRoute>
            } />
            <Route path="/training" element={
              <ProtectedRoute>
                <AppLayout><FederatedTraining /></AppLayout>
              </ProtectedRoute>
            } />
            <Route path="/security" element={
              <ProtectedRoute>
                <AppLayout><Security /></AppLayout>
              </ProtectedRoute>
            } />
            <Route path="/analytics" element={
              <ProtectedRoute>
                <AppLayout><Analytics /></AppLayout>
              </ProtectedRoute>
            } />
            <Route path="/experiments" element={
              <ProtectedRoute>
                <AppLayout><Experiments /></AppLayout>
              </ProtectedRoute>
            } />

            {/* Researcher or Admin */}
            <Route path="/audit" element={
              <ProtectedRoute requiredRole="researcher">
                <AppLayout><AuditLogs /></AppLayout>
              </ProtectedRoute>
            } />

            {/* Admin only */}
            <Route path="/admin" element={
              <ProtectedRoute requiredRole="admin">
                <AppLayout><Admin /></AppLayout>
              </ProtectedRoute>
            } />

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </div>
      </AuthProvider>
    </BrowserRouter>
  )
}
