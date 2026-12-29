import { brand } from "@/config/brand";

// Deliberately read-only. Opening an example never writes to a workspace.
const scenarios = [
    ["AI Receptionist", "Small office", "Identify the reason for calling and suggest the right department", "hours and department directory", "a department is unavailable", "ขอคุยฝ่ายบัญชี", "ต้องการสอบถามเรื่องใบแจ้งหนี้หรือเรื่องอื่นคะ"],
    ["Personal Assistant", "Individual", "Screen a request and ask permission to take a message", "public availability and approved contacts", "the caller requests a private location", "ตอนนี้อยู่ที่ไหน", "ฉันเปิดเผยตำแหน่งไม่ได้ค่ะ รับฝากข้อความไหมคะ"],
    ["Restaurant Reservation Assistant", "Restaurant", "Collect party size, preferred time and seating needs", "seating policy and live availability", "allergies require kitchen review", "จองโต๊ะสี่คนพรุ่งนี้", "ต้องการมื้อกลางวันหรือเย็นคะ ตอนนี้ยังไม่ได้ยืนยันโต๊ะค่ะ"],
    ["Appointment Booking Assistant", "Service desk", "Clarify service, preferred date and time zone", "calendar, service durations and cancellation rules", "an existing appointment needs to change", "ขอนัดบ่ายสอง", "เป็นวันที่เท่าไร และใช้เวลาประเทศไทยใช่ไหมคะ"],
    ["Hotel Receptionist", "Hotel", "Collect check-in, check-out and room preferences", "current inventory and approved rate plans", "the guest requests a refund", "มีห้องว่างไหม", "เข้าพักวันไหนและกี่คืนคะ"],
    ["Customer Support Agent", "Service team", "Clarify symptoms and explain verified troubleshooting steps", "approved help articles and incident status", "identity verification is needed", "เข้าใช้งานไม่ได้", "ขึ้นข้อความอะไรคะ กรุณาอย่าอ่านรหัสผ่านให้ฟังนะคะ"],
    ["Lead Qualification Agent", "Sales team", "Understand needs and obtain permission for follow-up", "product scope and consent rules", "custom pricing is requested", "อยากได้ระบบรับสาย", "โดยทั่วไปมีสายเข้าวันละประมาณกี่สายคะ"],
    ["Property Inquiry Assistant", "Property agency", "Clarify location, budget and viewing preferences", "current listings and public amenities", "the caller requests owner details", "อยากเช่าใกล้รถไฟฟ้า", "สนใจสถานีไหนและงบต่อเดือนเท่าไรคะ"],
    ["Missed Call Assistant", "Busy professional", "Ask whether to record a short message and preferred callback window", "availability and approved escalation contacts", "the caller reports an urgent issue", "ช่วยโทรกลับหน่อย", "สะดวกช่วงไหนคะ ฉันยังยืนยันเวลาโทรกลับไม่ได้ค่ะ"],
    ["Customer Survey Agent", "Research team", "Ask consent, collect one rating and invite an optional comment", "approved questions and opt-out policy", "a complaint needs a supervisor", "ไม่สะดวกตอบ", "ขอบคุณค่ะ ขอจบการสำรวจเพียงเท่านี้ค่ะ"],
] as const;

export function AgentExamples() {
    return (
        <section className="mt-10">
            <h2 className="text-xl font-semibold">{brand.name} examples</h2>
            <p className="mt-2 mb-4 text-sm text-muted-foreground">Copy an example into a blank canvas start prompt. Replace the sample details and review it before use.</p>
            {scenarios.map(([role, customer, goal, knowledge, escalate, caller, reply]) => (
                <details key={role} className="border-t py-4">
                    <summary className="cursor-pointer font-medium">{role} <span className="ml-2 text-sm font-normal text-muted-foreground">{customer}</span></summary>
                    <div className="mt-3 max-w-3xl select-all space-y-2 text-sm leading-6">
                        <p>You are the {role} for [Sample Lotus, fictional {customer.toLowerCase()}]. {goal}. Use only verified [business information] including {knowledge}.</p>
                        <p>Identify yourself as AI. Speak calmly in Thai or switch to English on request. Ask one question at a time. Offer human help if {escalate} or information is missing. Stop on refusal. Do not disclose private information, book, charge, send messages or claim a completed action.</p>
                        <p lang="th">ผู้โทร — {caller}<br />ผู้ช่วย — {reply}</p>
                    </div>
                </details>
            ))}
        </section>
    );
}
