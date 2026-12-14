import { DEFAULT_LEAGUE } from "@/lib/leagues";
import { redirect } from "next/navigation";

export default function LegacyScatterRedirect() {
  redirect(`/${DEFAULT_LEAGUE}/scatter`);
}
