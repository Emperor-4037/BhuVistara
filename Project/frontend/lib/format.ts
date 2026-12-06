export function pct(value: number | null | undefined, digits = 1): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "not reported";
  return `${(value * 100).toFixed(digits)}%`;
}

export function num(value: number | null | undefined, digits = 3): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "not reported";
  return value.toFixed(digits);
}

export function legalStatusLabel(status: string): string {
  const map: Record<string, string> = {
    in_force: "In force",
    amended: "Amended",
    repealed: "Repealed",
    non_statutory: "Non-statutory",
    unknown: "Unknown",
  };
  return map[status] ?? status;
}

export function checkedLabel(date: string | null | undefined): string {
  return date ? date : "not yet checked";
}

export const STATE_GEO_ID = "AP-S-28";

export const FOCUS_DISTRICTS: { geo_id: string; name: string }[] = [
  { geo_id: "AP-D-547", name: "Krishna" },
  { geo_id: "AP-D-544", name: "Visakhapatnam" },
  { geo_id: "AP-D-553", name: "Anantapur" },
  { geo_id: "AP-D-545", name: "East Godavari" },
];

export const GEO_OPTIONS = [{ geo_id: STATE_GEO_ID, name: "Andhra Pradesh (state)" }, ...FOCUS_DISTRICTS];

export const TARGET_CLASSES = ["net_area_sown", "non_agricultural_uses", "fallow_total", "forests", "other"] as const;

export const TARGET_LABELS: Record<string, string> = {
  net_area_sown: "Net area sown",
  non_agricultural_uses: "Non-agricultural uses",
  fallow_total: "Fallow land",
  forests: "Forests",
  other: "Other land-use categories",
};
