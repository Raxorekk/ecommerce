"use server";
import { cookies } from "next/headers";
import { apiFetch } from "@/lib/api";
import { ApiResponse, Cart, Product } from "@/types/api";
import { ApiError } from "@/lib/api";

export async function getCartData(): Promise<ApiResponse<Cart> | undefined> {
  try {
    const response = await apiFetch<Cart[]>("api/cart/", {
      method: "GET",
    });
    if (Array.isArray(response?.data) && response?.data.length > 0) {
      return { success: true, data: response?.data[0] };
    }
  } catch (error) {
    if (error instanceof ApiError) {
      return { success: false, status: error.status };
    }
  }
}

// The cookie is httpOnly, so only server code can remove it. Used after a paid order.
export async function clearGuestCartCookie() {
  const cookieStore = await cookies();
  cookieStore.delete("GUEST_CART_ID");
}

export async function addToCart(product_id: Product["id"], quantity: number) {
  const response = await apiFetch<Cart>("api/cart/add/", {
    method: "POST",
    body: JSON.stringify({
      product_id,
      quantity,
    }),
    credentials: 'include'
  });
  return response;
}

export async function deleteCartItem(itemId: Cart["items"][number]["id"]) {
  const response = await apiFetch<null>(`api/cart-items/${itemId}/`, {
    method: "DELETE",
  });
  return response;
}

export async function updateCartItemQuantity(
  itemId: Cart["items"][number]["id"],
  itemQuantity: Cart["items"][number]["quantity"],
) {
  const response = await apiFetch<Cart>(`api/cart-items/${itemId}/`, {
    method: "PATCH",
    body: JSON.stringify({
      quantity: itemQuantity,
    }),
  });
  return response;
}
