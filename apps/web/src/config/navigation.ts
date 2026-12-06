export interface NavigationItem {
  readonly label: string;
  readonly href: string;
  readonly external: boolean;
}

export const primaryNavigation: readonly NavigationItem[] = [
  {
    label: "Posts",
    href: "/",
    external: false,
  },
  {
    label: "PinBoard",
    href: "/pinboard",
    external: false,
  },
  {
    label: "Gallery",
    href: "/gallery",
    external: false,
  },
  {
    label: "Portfolio",
    href: "https://abrahambankole.dev/",
    external: true,
  },
];

export function isNavigationItemActive(
  item: NavigationItem,
  pathname: string,
): boolean {
  if (item.external) return false

  if (item.href === '/') 
    return (
      pathname === "/" ||
      pathname === "/posts" ||
      pathname.startsWith("/posts/")
    );

  return (
    pathname === item.href ||
    pathname.startsWith(`${item.href}/`)
  )
}
