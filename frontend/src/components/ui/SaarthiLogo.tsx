import Image from "next/image";

export function SaarthiLogo({
  size = 40,
  className = "",
  priority = false,
}: {
  size?: number;
  className?: string;
  priority?: boolean;
}) {
  return (
    <Image
      src="/saarthi-logo.png"
      alt=""
      width={size}
      height={size}
      priority={priority}
      className={`shrink-0 rounded-xl object-cover ${className}`}
    />
  );
}
