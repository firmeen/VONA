import type { ReactNode } from "react";

import { BrandLogo } from "@/components/BrandLogo";
import { brand } from "@/config/brand";

export function AuthShell({ children }: { children: ReactNode }) {
  return (
    <div className="grid min-h-svh bg-background lg:grid-cols-2">
      <main className="flex flex-col justify-center px-6 py-12 sm:px-12">
        <div className="mx-auto w-full max-w-sm space-y-7">
          <BrandLogo className="mb-10 h-9" />
          {children}
        </div>
      </main>
      <aside className="relative m-4 ml-0 hidden flex-col justify-between overflow-hidden rounded-3xl border border-white/10 bg-[#14171F] p-12 text-slate-50 lg:flex xl:p-16">
        <p className="text-xs font-medium tracking-[0.18em] text-[#B6B3FF] uppercase">AI voice agent platform</p>
        <div className="relative -mx-16" aria-hidden>
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={brand.assets.artwork} alt="" className="w-full" />
        </div>
        <div>
          <p className="max-w-md text-5xl font-semibold leading-[1.08] tracking-tight xl:text-6xl">{brand.tagline}</p>
          <p className="mt-5 max-w-sm text-base leading-7 text-slate-300">Design your agent’s conversations, connect a phone line and review calls in one workspace.</p>
        </div>
      </aside>
    </div>
  );
}
