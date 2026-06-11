import { Route, Routes } from "react-router-dom";

import { RequireAuth } from "./components/Layout";
import CollaboratorProfile from "./pages/CollaboratorProfile";
import DashboardGeral from "./pages/DashboardGeral";
import EngineeringDashboard from "./pages/EngineeringDashboard";
import FlowMetricsPage from "./pages/FlowMetricsPage";
import IngestionSettings from "./pages/IngestionSettings";
import Login from "./pages/Login";
import Members from "./pages/Members";
import Squads from "./pages/Squads";

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route element={<RequireAuth />}>
        <Route path="/" element={<EngineeringDashboard />} />
        <Route path="/dashboard-geral" element={<DashboardGeral />} />
        <Route path="/squads" element={<Squads />} />
        <Route path="/membros" element={<Members />} />
        <Route path="/membros/:email" element={<CollaboratorProfile />} />
        <Route path="/fluxo" element={<FlowMetricsPage />} />
        <Route path="/ingestao" element={<IngestionSettings />} />
      </Route>
    </Routes>
  );
}
