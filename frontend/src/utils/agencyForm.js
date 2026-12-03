
import {
  toDateInput,
  toDateTimeLocal,
} from "./agency";

export const LICENSE_STATUSES = [
  "Active",
  "Suspended",
  "Expired",
  "Cancelled",
];

export const emptyAgencyValues = {
  name: "",
  rl_number: "",
  license_status: "Active",
  license_expiry: "",
  source_url: "",
  last_verified_at: "",
};

export function agencyToFormValues(agency) {
  return {
    name: agency.name ?? "",
    rl_number: agency.rl_number ?? "",
    license_status: agency.license_status ?? "Active",
    license_expiry: toDateInput(agency.license_expiry),
    source_url: agency.source_url ?? "",
    last_verified_at: toDateTimeLocal(agency.last_verified_at),
  };
}
