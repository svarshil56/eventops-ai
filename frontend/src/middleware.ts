import { clerkMiddleware, createRouteMatcher } from "@clerk/nextjs/server";
import { NextResponse } from "next/server";

const isPublicRoute = createRouteMatcher([
  "/",
  "/robots.txt",
  "/sitemap.xml",
  "/sign-in(.*)",
  "/sign-up(.*)",
  "/__clerk(.*)",
]);

const isInternalRoute = createRouteMatcher([
  "/overview(.*)",
  "/knowledge(.*)",
  "/intelligence(.*)",
  "/alerts(.*)",
  "/status(.*)",
]);

const clerkConfigured =
  process.env.NEXT_PUBLIC_DEMO_MODE !== "true" &&
  Boolean(process.env.NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY);

export default clerkConfigured
  ? clerkMiddleware(
      async (auth, request) => {
        if (isInternalRoute(request)) return NextResponse.redirect(new URL("/", request.url));
        if (!isPublicRoute(request)) {
          await auth.protect();
        }
      },
      { frontendApiProxy: { enabled: true } },
    )
  : function passthroughMiddleware(request: Parameters<typeof isPublicRoute>[0]) {
      if (isInternalRoute(request)) return NextResponse.redirect(new URL("/", request.url));
      if (
        process.env.NODE_ENV === "production" &&
        process.env.NEXT_PUBLIC_DEMO_MODE !== "true" &&
        !isPublicRoute(request)
      ) {
        return new NextResponse("Workspace authentication is not configured.", { status: 503 });
      }
      return NextResponse.next();
    };

export const config = {
  matcher: [
    "/__clerk/(.*)",
    "/((?!_next|[^?]*\\.(?:html?|css|js(?!on)|jpe?g|webp|png|gif|svg|ttf|woff2?|ico|csv|docx?|xlsx?|zip|webmanifest)).*)",
    "/(api|trpc)(.*)",
  ],
};
