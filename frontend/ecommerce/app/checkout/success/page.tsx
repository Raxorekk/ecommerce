"use client";
import "../../globals.css";
import { useContext, useEffect } from "react";
import Link from "next/link";
import { Check } from "lucide-react";
import { clearGuestCartCookie } from "@/app/actions/cart";
import { CartContext } from "@/app/context/CartContext";

const Page = () => {
  const { handleFetchCartData } = useContext(CartContext);

  useEffect(() => {
    const clearCart = async () => {
      // remove the guest cookie first, so the refetch below no longer finds the old cart
      await clearGuestCartCookie();
      // refresh the cart state, which also zeroes the navbar counter
      await handleFetchCartData();
    };

    clearCart();
  }, [handleFetchCartData]);

  return (
    <div className="bg-background nav-margin mb-10 lg:mb-16">
      <div className="custom-container mx-auto inline-padding">
        <div className="flex flex-col w-full card bg-card/40 rounded-2xl items-center justify-center py-20 px-6">
          <div className="bg-light-blue/10 p-4 rounded-full mb-4">
            <Check className="h-7 w-7 text-light-blue" />
          </div>
          <h1 className="font-semibold text-2xl mb-1">Thank you for your order</h1>
          <p className="text-sm text-muted-foreground mb-6 text-center">
            Your payment is being confirmed. We&apos;ll email you the details shortly.
          </p>
          <Link
            className="blue-button text-primary-foreground tracking-wider text-sm px-6 py-3 uppercase font-semibold cursor-pointer hover:opacity-90 transition-opacity"
            href="/"
          >
            Continue shopping
          </Link>
        </div>
      </div>
    </div>
  );
};

export default Page;
