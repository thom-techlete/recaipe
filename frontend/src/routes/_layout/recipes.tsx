import { createFileRoute, Outlet } from "@tanstack/react-router"

export const Route = createFileRoute("/_layout/recipes")({
  component: RecipesLayout,
})

function RecipesLayout() {
  // Render child routes (index, add, add-from-text, add-from-url, $id)
  return <Outlet />
}
