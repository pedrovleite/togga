/**
 * Render raw DGSI "legislação/jurisprudência citada" as a list.
 * Falls back to a single paragraph when only one item is detected.
 */
const RECOGNIZED = /^(Acórdão\s+do\s+\w+|Acórdão\s+n\.?[ºo]?|Decreto-Lei\s+n\.?[ºo]?|DL\s+n\.?[ºo]?|Lei\s+n\.?[ºo]?)\b/i;

function splitItems(raw: string): string[] {
  return raw
    .split(/[;\n]+/)
    .map((s) => s.trim())
    .filter(Boolean);
}

function CitedItem({ text }: { text: string }) {
  const match = text.match(RECOGNIZED);
  if (!match) return <>{text}</>;
  const head = match[0];
  const rest = text.slice(head.length);
  return (
    <>
      <span className="font-medium text-neutral-900 dark:text-neutral-100">{head}</span>
      {rest}
    </>
  );
}

export function CitedList({ raw }: { raw: string }) {
  const items = splitItems(raw);
  if (items.length <= 1) {
    return (
      <p className="mt-4 whitespace-pre-line text-sm text-neutral-600 dark:text-neutral-300">
        {raw}
      </p>
    );
  }
  return (
    <ul className="mt-4 list-disc space-y-1 pl-5 text-sm text-neutral-600 marker:text-neutral-400 dark:text-neutral-300 dark:marker:text-neutral-600">
      {items.map((item, i) => (
        <li key={i}>
          <CitedItem text={item} />
        </li>
      ))}
    </ul>
  );
}
