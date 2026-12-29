import { useRouter } from 'next/navigation';
import { useState, useTransition } from 'react';
import { toast } from 'sonner';

import { createWorkflowApiV1WorkflowCreateDefinitionPost } from '@/client/sdk.gen';
import { detailFromError } from '@/lib/apiError';
import { useAuth } from '@/lib/auth';
import logger from '@/lib/logger';
import { getRandomId } from '@/lib/utils';

const BLANK_WORKFLOW_DEFINITION = {
    nodes: [
        {
            id: "1",
            type: "startCall",
            position: { x: 175, y: 60 },
            data: {
                greeting: "สวัสดีค่ะ ฉันเป็นผู้ช่วย AI วันนี้ให้ช่วยอะไรดีคะ",
                prompt: "ตอบเป็นภาษาไทยอย่างเป็นธรรมชาติ ใช้ภาษาอังกฤษเมื่อผู้โทรต้องการ สนทนาสั้น ๆ ทีละประเด็น หากฟังไม่ชัดให้ถามซ้ำ ทวนชื่อ ตัวเลข และวันเวลาเมื่อจำเป็น ใช้เฉพาะข้อมูลที่ตรวจสอบได้ หากไม่มีข้อมูลให้แจ้งตามตรง ขอคำยืนยันก่อนดำเนินการที่ได้รับอนุญาต ห้ามอ้างว่าทำรายการสำเร็จหากยังไม่ได้รับผลยืนยัน",
                name: "start call",
                allow_interrupt: true,
                invalid: false,
                validationMessage: null,
                add_global_prompt: false,
                delayed_start: false,
                is_start: true,
                selected_through_edge: false,
                hovered_through_edge: false,
                extraction_enabled: false,
                selected: false,
                dragging: false,
            },
        },
    ],
    edges: [],
    viewport: { x: 808, y: 269, zoom: 0.75 },
};

/** Creates an agent from a one-node starter canvas and opens it in the editor. */
export function useCreateBlankWorkflow() {
    const router = useRouter();
    const { user, loading: authLoading, getAccessToken } = useAuth();
    const [isCreating, setIsCreating] = useState(false);
    const [isOpening, startOpening] = useTransition();
    // Creating needs a signed-in user; callers disable the action until then.
    const ready = !authLoading && Boolean(user);

    const createBlankWorkflow = async () => {
        if (isCreating || isOpening || !ready) return;
        setIsCreating(true);

        try {
            const accessToken = await getAccessToken();
            const name = `Workflow-${getRandomId()}`;
            const response = await createWorkflowApiV1WorkflowCreateDefinitionPost({
                body: {
                    name,
                    workflow_definition: BLANK_WORKFLOW_DEFINITION as unknown as { [key: string]: unknown },
                },
                headers: {
                    'Authorization': `Bearer ${accessToken}`,
                },
            });

            if (response.error || !response.data?.id) {
                toast.error(detailFromError(response.error, 'Failed to create workflow'));
                return;
            }
            const workflowId = response.data.id;
            startOpening(() => router.push(`/workflow/${workflowId}`));
        } catch (err) {
            logger.error(`Error creating blank workflow: ${err}`);
            toast.error('Failed to create workflow');
        } finally {
            setIsCreating(false);
        }
    };

    const pendingLabel = isCreating ? 'Creating Agent…' : isOpening ? 'Opening Agent…' : null;
    return { createBlankWorkflow, pendingLabel, ready };
}
