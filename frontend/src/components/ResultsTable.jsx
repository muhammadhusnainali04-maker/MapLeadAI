import { safeUrl } from "../services/safeUrl.js";
import { td, th } from "./ui.js";

export default function ResultsTable({ results }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[720px]">
        <thead className="border-b border-edge">
          <tr>
            {["Business", "Category", "Phone", "Address", "Website", "Rating"].map((h) => (
              <th key={h} className={th}>{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {results.map((r, i) => {
            const site = safeUrl(r.website);
            return (
              <tr key={`${r.provider_place_id ?? r.name}-${i}`} className="border-b border-edge last:border-0">
                <td className={`${td} font-medium`}>{r.name}</td>
                <td className={`${td} text-muted`}>{r.category ?? "-"}</td>
                <td className={td}>{r.phone ?? "-"}</td>
                <td className={`${td} max-w-xs truncate text-muted`}>{r.address ?? "-"}</td>
                <td className={td}>
                  {site ? (
                    <a href={site} target="_blank" rel="noopener noreferrer" className="text-accent hover:underline">
                      Visit
                    </a>
                  ) : "-"}
                </td>
                <td className={td}>{r.rating ?? "-"}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
