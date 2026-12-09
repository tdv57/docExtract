import { useId, type ReactNode } from 'react';
import type { JobPosting } from '@/contract/events.generated';
import { cn } from '@/lib/utils';
import {
  formatContract,
  formatExperience,
  formatRemote,
  formatSalary,
  formatText,
} from '@/service/tools/JobPostingService';
import { JOB_POSTING_FIELD_LABELS, NOT_SPECIFIED } from '@/service/tools/JobPostingService.label';

type JobPostingCardPropsT = {
  jobPosting: JobPosting;
};

export function JobPostingCard({ jobPosting }: JobPostingCardPropsT) {
  const fields = [
    { label: JOB_POSTING_FIELD_LABELS.company, value: formatText(jobPosting.company_name) },
    { label: JOB_POSTING_FIELD_LABELS.location, value: formatText(jobPosting.location) },
    { label: JOB_POSTING_FIELD_LABELS.contract, value: formatContract(jobPosting.contract_type) },
    { label: JOB_POSTING_FIELD_LABELS.salary, value: formatSalary(jobPosting.salary) },
    { label: JOB_POSTING_FIELD_LABELS.remote, value: formatRemote(jobPosting.remote_policy) },
    {
      label: JOB_POSTING_FIELD_LABELS.experience,
      value: formatExperience(jobPosting.experience_min_years, jobPosting.experience_max_years),
    },
  ];

  return (
    <article className="flex min-w-0 flex-col gap-4 rounded-lg border bg-card p-4 text-sm text-card-foreground">
      <h3 className="min-w-0 break-words text-base font-semibold">{jobPosting.title}</h3>
      <dl className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        {fields.map((field) => (
          <JobPostingField key={field.label} label={field.label}>
            {field.value}
          </JobPostingField>
        ))}
        <JobPostingField label={JOB_POSTING_FIELD_LABELS.stack} className="sm:col-span-2">
          <SkillList skills={jobPosting.required_skills} />
        </JobPostingField>
      </dl>
    </article>
  );
}

type JobPostingFieldPropsT = {
  label: string;
  children: ReactNode;
  className?: string;
};

function JobPostingField({ label, children, className }: JobPostingFieldPropsT) {
  const labelId = useId();
  return (
    <div className={cn('flex min-w-0 flex-col gap-1', className)}>
      <dt id={labelId} className="text-xs text-muted-foreground">
        {label}
      </dt>
      <dd aria-labelledby={labelId} className="break-words">
        {children}
      </dd>
    </div>
  );
}

function SkillList({ skills }: { skills: string[] }) {
  if (skills.length === 0) return NOT_SPECIFIED;
  return (
    <ul className="flex flex-wrap gap-1">
      {skills.map((skill, index) => (
        <li
          key={`${skill}--${index}`}
          className="break-words rounded-md bg-muted px-2 py-0.5 text-xs"
        >
          {skill}
        </li>
      ))}
    </ul>
  );
}
