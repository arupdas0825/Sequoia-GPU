import { Gallery } from "../components/Gallery";
export function Dashboard({ pid }: { pid: number }) {
  return <Gallery pid={pid} mode="dashboard" />;
}
