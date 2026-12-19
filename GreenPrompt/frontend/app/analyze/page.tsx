import { redirect } from "next/navigation";

/** The old Analyze page moved to /optimizer. */
export default function AnalyzeRedirect() {
  redirect("/optimizer");
}
