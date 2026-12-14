import { DEFAULT_LEAGUE } from "@/lib/leagues";
import { redirect } from "next/navigation";

export default function LegacyCompararRedirect() {
  redirect(`/${DEFAULT_LEAGUE}/comparar`);
}
