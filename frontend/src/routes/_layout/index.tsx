import { useQuery } from "@tanstack/react-query"
import { createFileRoute, Link } from "@tanstack/react-router"
import {
  BookOpen,
  Clock,
  FileText,
  Globe,
  Plus,
  Star,
  UtensilsCrossed,
} from "lucide-react"

import { RecipesService } from "@/client"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import useAuth from "@/hooks/useAuth"

export const Route = createFileRoute("/_layout/")({
  component: Dashboard,
  head: () => ({
    meta: [
      {
        title: "Dashboard - RecAIPe",
      },
    ],
  }),
})

function Dashboard() {
  const { user: currentUser } = useAuth()
  const { data: recipes } = useQuery({
    queryFn: () => RecipesService.readRecipes({ skip: 0, limit: 100 }),
    queryKey: ["recipes"],
  })

  const totalRecipes = recipes?.count ?? 0
  const favoriteCount =
    recipes?.data.filter((r) => r.favorite).length ?? 0
  const recentRecipes = recipes?.data.slice(0, 5) ?? []

  // Collect all unique cuisine tags
  const cuisineTags = new Set<string>()
  recipes?.data.forEach((r) =>
    r.cuisine_tags?.forEach((t) => cuisineTags.add(t)),
  )

  return (
    <div className="flex flex-col gap-8">
      {/* Welcome */}
      <div>
        <h1 className="text-2xl font-bold tracking-tight truncate max-w-sm">
          Hi, {currentUser?.full_name || currentUser?.email} 👋
        </h1>
        <p className="text-muted-foreground">
          Welcome to RecAIPe — your AI-powered recipe manager
        </p>
      </div>

      {/* Quick Actions */}
      <div>
        <h2 className="text-lg font-semibold mb-3">Quick Actions</h2>
        <div className="grid gap-3 sm:grid-cols-3">
          <Link to="/recipes/add-from-text" className="group">
            <Card className="h-full transition-all hover:shadow-md hover:border-primary/30 group-hover:-translate-y-0.5 cursor-pointer">
              <CardContent className="flex items-center gap-3 py-4">
                <div className="rounded-lg bg-primary/10 p-2">
                  <FileText className="size-5 text-primary" />
                </div>
                <div>
                  <p className="text-sm font-medium">Add from Text</p>
                  <p className="text-xs text-muted-foreground">
                    Paste & extract
                  </p>
                </div>
              </CardContent>
            </Card>
          </Link>
          <Link to="/recipes/add-from-url" className="group">
            <Card className="h-full transition-all hover:shadow-md hover:border-primary/30 group-hover:-translate-y-0.5 cursor-pointer">
              <CardContent className="flex items-center gap-3 py-4">
                <div className="rounded-lg bg-primary/10 p-2">
                  <Globe className="size-5 text-primary" />
                </div>
                <div>
                  <p className="text-sm font-medium">Add from URL</p>
                  <p className="text-xs text-muted-foreground">
                    Import from web
                  </p>
                </div>
              </CardContent>
            </Card>
          </Link>
          <Link to="/recipes/add" className="group">
            <Card className="h-full transition-all hover:shadow-md hover:border-primary/30 group-hover:-translate-y-0.5 cursor-pointer">
              <CardContent className="flex items-center gap-3 py-4">
                <div className="rounded-lg bg-primary/10 p-2">
                  <Plus className="size-5 text-primary" />
                </div>
                <div>
                  <p className="text-sm font-medium">All Methods</p>
                  <p className="text-xs text-muted-foreground">
                    Choose how to add
                  </p>
                </div>
              </CardContent>
            </Card>
          </Link>
        </div>
      </div>

      {/* Stats */}
      <div>
        <h2 className="text-lg font-semibold mb-3">Overview</h2>
        <div className="grid gap-3 grid-cols-2 sm:grid-cols-3">
          <Card>
            <CardContent className="py-4">
              <div className="flex items-center gap-2 text-muted-foreground mb-1">
                <BookOpen className="size-4" />
                <span className="text-xs">Total Recipes</span>
              </div>
              <p className="text-2xl font-bold">{totalRecipes}</p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="py-4">
              <div className="flex items-center gap-2 text-muted-foreground mb-1">
                <Star className="size-4" />
                <span className="text-xs">Favorites</span>
              </div>
              <p className="text-2xl font-bold">{favoriteCount}</p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="py-4">
              <div className="flex items-center gap-2 text-muted-foreground mb-1">
                <UtensilsCrossed className="size-4" />
                <span className="text-xs">Cuisines</span>
              </div>
              <p className="text-2xl font-bold">{cuisineTags.size}</p>
            </CardContent>
          </Card>
        </div>
      </div>

      {/* Recent Recipes */}
      {recentRecipes.length > 0 && (
        <div>
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-lg font-semibold">Recent Recipes</h2>
            <Button variant="ghost" size="sm" asChild>
              <Link to="/recipes">View all</Link>
            </Button>
          </div>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {recentRecipes.map((recipe) => {
              const totalTime =
                (recipe.preparation_time_minutes || 0) +
                (recipe.cooking_time_minutes || 0)

              return (
                <Link
                  key={recipe.id}
                  to="/recipes/$id"
                  params={{ id: recipe.id }}
                  className="group"
                >
                  <Card className="h-full transition-all hover:shadow-md hover:border-primary/30 group-hover:-translate-y-0.5">
                    <CardHeader className="pb-2">
                      <div className="flex items-start justify-between gap-2">
                        <CardTitle className="text-base line-clamp-1">
                          {recipe.title}
                        </CardTitle>
                        {recipe.favorite && (
                          <Star className="size-4 fill-yellow-400 text-yellow-400 shrink-0" />
                        )}
                      </div>
                      {recipe.description && (
                        <CardDescription className="line-clamp-2">
                          {recipe.description}
                        </CardDescription>
                      )}
                    </CardHeader>
                    <CardContent>
                      <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
                        {totalTime > 0 && (
                          <span className="flex items-center gap-1">
                            <Clock className="size-3" />
                            {totalTime} min
                          </span>
                        )}
                        {recipe.cuisine_tags?.map((tag) => (
                          <Badge
                            key={tag}
                            variant="secondary"
                            className="text-xs"
                          >
                            {tag}
                          </Badge>
                        ))}
                      </div>
                    </CardContent>
                  </Card>
                </Link>
              )
            })}
          </div>
        </div>
      )}
    </div>
  )
}
