import { ArrowUpRight, AudioLines, Boxes, Phone } from "lucide-react";
import Link from "next/link";

import { PageLayout } from "@/components/layout/PageLayout";
import { brand } from "@/config/brand";

import { AgentExamples } from "./AgentExamples";

const links = [
    { title: "Voice agents", body: "Build a call flow or open an existing agent.", href: "/workflow", icon: AudioLines },
    { title: "Models", body: "Choose the language, transcription and voice services for your agents.", href: "/model-configurations", icon: Boxes },
    { title: "Telephony", body: "Connect a carrier and assign phone numbers to call flows.", href: "/telephony-configurations", icon: Phone },
];

export default function OverviewPage() {
    return (
        <PageLayout title={`Welcome to ${brand.name}`} description={brand.tagline}>
            <div className="grid gap-4 md:grid-cols-3">
                {links.map(({ title, body, href, icon: Icon }) => (
                    <Link key={href} href={href} className="group rounded-2xl border bg-card p-6 transition-colors hover:border-ring focus-visible:ring-2 focus-visible:ring-ring">
                        <div className="flex items-center justify-between">
                            <Icon aria-hidden className="size-6 text-primary" />
                            <ArrowUpRight aria-hidden className="size-5 text-muted-foreground group-hover:text-primary" />
                        </div>
                        <h2 className="mt-8 text-lg font-semibold">{title}</h2>
                        <p className="mt-2 text-sm leading-6 text-muted-foreground">{body}</p>
                    </Link>
                ))}
            </div>
            <AgentExamples />
        </PageLayout>
    );
}
