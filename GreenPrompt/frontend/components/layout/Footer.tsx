import Link from "next/link";
import { registry } from "@/lib/registry";
import { NAV_LINKS } from "@/utils/constants";
import Logo from "./Logo";

export default function Footer() {
  const { meta } = registry;
  return (
    <footer className="mt-auto border-t border-line bg-surface/50">
      <div className="container grid gap-10 py-12 md:grid-cols-[1.4fr_1fr_1fr]">
        <div>
          <div className="flex items-center gap-2">
            <Logo className="h-5 w-5" />
            <span className="font-serif text-base font-semibold">GreenPrompt</span>
          </div>
          <p className="mt-3 max-w-sm text-[0.8rem] leading-6 text-ink-3">
            Energy estimates for language-model requests, built on measurements of 14 open models on an NVIDIA A100. GPU board energy only;
            your hardware may differ.
          </p>
        </div>
        <div>
          <p className="text-2xs font-semibold uppercase tracking-wider text-ink-3">Platform</p>
          <ul className="mt-3 space-y-2 text-sm">
            {NAV_LINKS.map((l) => (
              <li key={l.href}>
                <Link href={l.href} className="text-ink-2 hover:text-ink">
                  {l.label}
                </Link>
              </li>
            ))}
          </ul>
        </div>
        <div>
          <p className="text-2xs font-semibold uppercase tracking-wider text-ink-3">Research</p>
          <ul className="mt-3 space-y-3 text-[0.8rem] leading-5 text-ink-2">
            {[meta.sources.paper1, meta.sources.paper2].map((p) => (
              <li key={p.title}>
                <Link href="/research" className="hover:text-ink">
                  {p.title.split("?")[0]}?
                </Link>
                <span className="block text-ink-3">{p.status}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>
      <div className="border-t border-line">
        <div className="container flex flex-wrap items-center justify-between gap-2 py-4 text-2xs text-ink-3">
          <span>Data registry built {meta.generated} from the frozen study outputs.</span>
          <span>Mishra · Gola · Dhaka · Kumar</span>
        </div>
      </div>
    </footer>
  );
}
