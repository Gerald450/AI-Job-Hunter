"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";

import { fetchContacts, setJobFollowUp } from "@/lib/api";
import type { Job } from "@/types/job";

function dateValue(value: string | null | undefined): string {
  if (!value) return "";
  return value.slice(0, 10);
}

export function AppliedFollowUp({ job }: { job: Job }) {
  const queryClient = useQueryClient();
  const [followUpOn, setFollowUpOn] = useState(dateValue(job.follow_up_on));
  const [saveError, setSaveError] = useState<string | null>(null);
  const company = job.company.trim();
  const canMatchContacts =
    company.length > 0 && company.toLowerCase() !== "unknown";

  useEffect(() => {
    setFollowUpOn(dateValue(job.follow_up_on));
  }, [job.follow_up_on, job.id]);

  const contactsQuery = useQuery({
    queryKey: ["reachout", "company", company.toLowerCase()],
    queryFn: () =>
      fetchContacts({
        company,
        limit: 8,
        sort: "importance",
        order: "desc",
      }),
    enabled: canMatchContacts,
  });

  const saveFollowUp = useMutation({
    mutationFn: (next: string | null) => setJobFollowUp(job.id, next),
    onSuccess: (updated) => {
      setSaveError(null);
      setFollowUpOn(dateValue(updated.follow_up_on));
      void queryClient.invalidateQueries({ queryKey: ["jobs"] });
    },
    onError: () => {
      setSaveError("Could not save the follow-up date.");
    },
  });

  const contacts = contactsQuery.data?.contacts ?? [];

  return (
    <div
      className="flex flex-col gap-3 rounded-lg bg-slate-50 px-3 py-3 ring-1 ring-slate-200"
      role="region"
      aria-label={`Follow up for ${job.company}`}
    >
      <label className="flex flex-col gap-1 text-sm font-medium text-slate-700">
        Follow up
        <input
          type="date"
          value={followUpOn}
          onChange={(event) => {
            const next = event.target.value;
            setFollowUpOn(next);
            saveFollowUp.mutate(next || null);
          }}
          className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm font-normal text-slate-900 outline-none focus:border-blue-600 focus:ring-2 focus:ring-blue-600/20 sm:w-48"
        />
      </label>
      {saveError ? <p className="text-sm text-rose-700">{saveError}</p> : null}

      <div>
        <p className="text-sm font-medium text-slate-700">
          Contacts at {job.company}
        </p>
        {!canMatchContacts ? (
          <p className="mt-1 text-sm text-slate-500">
            No company name to match.
          </p>
        ) : contactsQuery.isLoading ? (
          <p className="mt-1 text-sm text-slate-500">Loading contacts…</p>
        ) : contactsQuery.isError ? (
          <p className="mt-1 text-sm text-rose-700">Could not load contacts.</p>
        ) : contacts.length === 0 ? (
          <p className="mt-1 text-sm text-slate-500">
            No saved contacts at {job.company}.
          </p>
        ) : (
          <ul className="mt-1.5 space-y-1.5">
            {contacts.map((contact) => (
              <li key={contact.id} className="text-sm text-slate-700">
                <span className="font-medium text-slate-900">{contact.name}</span>
                {contact.role ? (
                  <span className="text-slate-500"> · {contact.role}</span>
                ) : null}
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
