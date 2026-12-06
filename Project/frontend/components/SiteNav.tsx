"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { ROLES, useRole, type Role } from "@/lib/role";

const LINKS = [
  { href: "/", label: "Overview" },
  { href: "/dashboard", label: "Dashboard" },
  { href: "/map", label: "Map" },
  { href: "/projection", label: "Projection" },
  { href: "/assistant", label: "Assistant" },
  { href: "/repository", label: "Repository" },
];

const ROLE_LABEL: Record<Role, string> = { official: "Official", researcher: "Researcher", public: "Public" };

export function SiteNav() {
  const pathname = usePathname();
  const { role, setRole } = useRole();
  return (
    <header className="border-b border-slate-300 bg-white">
      <div className="mx-auto flex w-full max-w-6xl flex-col gap-3 px-4 py-3 sm:px-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <Link href="/" className="text-lg font-bold text-green-900">
            BhuVistara
          </Link>
          <label className="flex items-center gap-2 text-sm text-slate-800">
            <span>View detail</span>
            <select
              className="rounded border border-slate-400 bg-white px-2 py-1"
              value={role}
              onChange={(e) => setRole(e.target.value as Role)}
            >
              {ROLES.map((r) => (
                <option key={r} value={r}>
                  {ROLE_LABEL[r]}
                </option>
              ))}
            </select>
          </label>
        </div>
        <nav aria-label="Main">
          <ul className="flex flex-wrap gap-2 text-sm">
            {LINKS.map((link) => {
              const active = pathname === link.href;
              return (
                <li key={link.href}>
                  <Link
                    href={link.href}
                    aria-current={active ? "page" : undefined}
                    className={`inline-block rounded px-3 py-2 ${
                      active ? "bg-green-900 text-white" : "text-slate-900 underline-offset-2 hover:underline"
                    }`}
                  >
                    {link.label}
                  </Link>
                </li>
              );
            })}
          </ul>
        </nav>
      </div>
    </header>
  );
}
