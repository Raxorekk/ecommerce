"use client";
import React from "react";
import { usePathname, useSearchParams } from "next/navigation";
import { Category } from "@/types/api";
import Link from "next/link";

const ProductListFilters = ({
  specifications,
}: {
  specifications: Category["specifications"] | undefined;
}) => {
  const pathName = usePathname();
  const searchParams = useSearchParams();

  if (!specifications) return null;

  return (
    <>
      {specifications.map((spec) => {
        return (
          <div
            className="flex flex-col not-first:mt-6 text-muted-foreground"
            key={spec.name}
          >
            <p className="text-xs tracking-wider font-semibold uppercase mb-3">
              {spec.name}
            </p>
            {spec.values.map((value) => {
              const params = new URLSearchParams(searchParams.toString());
              const isActive = params.getAll(spec.slug).includes(value);

              // clicking an active value removes only that value, otherwise it is added next to the others
              if (isActive) {
                params.delete(spec.slug, value);
              } else {
                params.append(spec.slug, value);
              }
              // a different set of filters makes the current page number meaningless
              params.delete("page");

              const query = params.toString();

              return (
                <Link
                  href={query ? `${pathName}?${query}` : pathName}
                  key={value}
                  className={`flex flex-row group items-center gap-3 px-3 py-2 rounded-md text-sm  ${isActive ? `bg-light-blue/10 text-light-blue font-medium` : `hover:text-foreground hover:bg-muted-foreground/10 transition-colors`}`}
                >
                  <span
                    className={`w-4 h-4 rounded border-2 flex items-center justify-center ${isActive ? `bg-light-blue` : `border-muted`}`}
                  >
                    {isActive && (
                      <span className="text-primary-foreground font-bold text-[10px]">
                        ✓
                      </span>
                    )}
                  </span>
                  {value}
                </Link>
              );
            })}
          </div>
        );
      })}
    </>
  );
};

export default ProductListFilters;
