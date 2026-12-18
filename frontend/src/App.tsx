import {
  BrowserRouter,
  Routes,
  Route,
  Navigate,
  useParams,
  useLocation,
} from "react-router-dom";
import { ThemeProvider } from "./context/ThemeContext";
import { ProjectList } from "./pages/ProjectList";
import { Upload } from "./pages/Upload";
import { Processing } from "./pages/Processing";
import { Dashboard } from "./pages/Dashboard";
import { GroupReview } from "./pages/GroupReview";
import { Benchmark } from "./pages/Benchmark";
import { Navbar } from "./components/Navbar";

function Project() {
  const pid = Number(useParams().id);
  const current = useLocation().pathname.split("/").pop();
  if (!Number.isSafeInteger(pid) || pid < 1) return <Navigate to="/" replace />;
  return (
    <>
      <Navbar pid={pid} />
      <main className="studio" key={pid + "-" + current}>
        {current === "upload" ? (
          <Upload pid={pid} />
        ) : current === "processing" ? (
          <Processing pid={pid} />
        ) : current === "dashboard" ? (
          <Dashboard pid={pid} />
        ) : (
          <GroupReview pid={pid} duplicates={current === "duplicates"} />
        )}
      </main>
    </>
  );
}
export default function App() {
  return (
    <ThemeProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<ProjectList />} />
          <Route
            path="/upload"
            element={
              <>
                <Navbar />
                <main className="studio">
                  <Upload />
                </main>
              </>
            }
          />
          {["dashboard", "review", "duplicates", "processing", "upload"].map(
            (path) => (
              <Route
                key={path}
                path={"/projects/:id/" + path}
                element={<Project />}
              />
            ),
          )}
          <Route path="/benchmark" element={<Benchmark />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </ThemeProvider>
  );
}
