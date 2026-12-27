'use client';

import { useRef, useState } from 'react';
import { AudioLines, X } from 'lucide-react';
import { InterviewCall } from './InterviewCall';
import { focusRing } from './ui';

export function DemoButton({ primary = false }: { primary?: boolean } = {}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [open, setOpen] = useState(false);

  return (
    <>
      <button
        type="button"
        aria-haspopup="dialog"
        onClick={() => {
          setOpen(true);
          dialog.current?.showModal();
        }}
        className={`inline-flex items-center justify-center gap-2 text-sm font-semibold text-white transition-colors ${
          primary ? 'min-h-12 w-full rounded-xl bg-brand-deep hover:bg-brand-deeper' : 'min-h-11 rounded-lg hover:text-teal-200'
        } ${focusRing}`}
      >
        <AudioLines size={17} aria-hidden /> Hear the demo
      </button>
      <dialog
        ref={dialog}
        aria-label="Voice interview demo"
        onClose={() => setOpen(false)}
        onClick={event => {
          if (event.target === event.currentTarget) dialog.current?.close();
        }}
        className="m-auto max-h-[95dvh] max-w-none overflow-y-auto rounded-[2rem] bg-transparent p-0 backdrop:bg-slate-950/65 backdrop:backdrop-blur-sm"
      >
        <div className="flex flex-col items-center gap-3">
          <button
            type="button"
            onClick={() => dialog.current?.close()}
            className={`inline-flex min-h-11 items-center gap-2 rounded-full bg-white px-5 text-sm font-semibold text-brand-deeper ${focusRing}`}
          >
            <X size={16} aria-hidden /> Close demo
          </button>
          {open && <InterviewCall />}
        </div>
      </dialog>
    </>
  );
}
