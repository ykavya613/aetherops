import { Navigate, Route, Routes } from 'react-router-dom'
import Layout from './layouts/Layout'
import Overview from './pages/Overview'
import Incidents from './pages/Incidents'
import CreateIncident from './pages/CreateIncident'
import IncidentWorkspace from './pages/IncidentWorkspace'
import AccountDetail from './pages/AccountDetail'
import Learning from './pages/Learning'
import SystemStatus from './pages/SystemStatus'
import { ImpactPage, MemoryPage } from './pages/PickerPages'

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Overview />} />
        <Route path="incidents" element={<Incidents />} />
        <Route path="incidents/new" element={<CreateIncident />} />
        <Route path="incidents/:incidentId" element={<IncidentWorkspace />} />
        <Route path="accounts/:accountId" element={<AccountDetail />} />
        <Route path="impact" element={<ImpactPage />} />
        <Route path="memory" element={<MemoryPage />} />
        <Route path="learning" element={<Learning />} />
        <Route path="status" element={<SystemStatus />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}
