import { createFileRoute } from '@tanstack/react-router'

export const Route = createFileRoute('/_layout/recipes/add-from-url')({
  component: RouteComponent,
})

function RouteComponent() {
  return <div>Hello "/_layout/recipes/add-from-url"!</div>
}
