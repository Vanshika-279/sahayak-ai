
export const Button = ({
  className = "",
  tone = "plain",
  ...p
}) => {
  const tones = {
    plain:
      "border border-[#D5E2CC] bg-[#FFFDF6] text-[#454B40] hover:bg-[#F5F1E5] hover:border-[#B9CDAE]",

    main:
      "border border-[#D36135] bg-[#D36135] text-white hover:bg-[#B9512B] hover:border-[#B9512B]",

    danger:
      "border border-[#E5B49C] bg-[#FAEEE8] text-[#A34C2E] hover:bg-[#F4D9CA]"
  };

  return (
    <button
      type="button"
      className={`inline-flex items-center justify-center gap-2 rounded-xl px-5 py-3 text-sm font-medium transition-colors duration-200 disabled:cursor-not-allowed disabled:opacity-50 ${tones[tone] || tones.plain} ${className}`}
      {...p}
    />
  );
};

export const Card = ({ className = "", ...p }) => (
  <div
    className={`rounded-2xl border border-[#D5E2CC] bg-[#FFFDF6] p-5 ${className}`}
    {...p}
  />
);

export const Alert = ({ children }) =>
  children ? (
    <p
      role="alert"
      className="rounded-xl border border-[#E6AA68]/50 bg-[#FFF4E8] p-4 text-sm font-normal leading-relaxed text-[#80552D]"
    >
      {children}
    </p>
  ) : null;

export const Sources = ({ list }) => (
  <ul className="list-disc space-y-2 break-all pl-6 text-sm">
    {list.map((s) => (
      <li key={s.url}>
        <a
          className="font-medium text-[#B9512B] underline decoration-[#D36135]/40 underline-offset-4 transition-colors hover:text-[#8F3D24]"
          href={s.url}
          target="_blank"
          rel="noreferrer"
        >
          {s.title}
        </a>{" "}
        <span className="text-[#777D70]">
          ({new URL(s.url).hostname})
        </span>
      </li>
    ))}
  </ul>
);
