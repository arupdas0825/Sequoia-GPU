import { Gallery } from "../components/Gallery";
export function GroupReview({
  pid,
  duplicates,
}: {
  pid: number;
  duplicates: boolean;
}) {
  return <Gallery pid={pid} mode={duplicates ? "duplicates" : "review"} />;
}
