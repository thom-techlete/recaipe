import { useSuspenseQuery } from "@tanstack/react-query"
import { createFileRoute, Link } from "@tanstack/react-router"
import {
  ArrowLeft,
  Check,
  Clock,
  ExternalLink,
  Globe,
  Leaf,
  Star,
  Users,
  UtensilsCrossed,
} from "lucide-react"
import { Suspense } from "react"

import { type RecipePublic, RecipesService } from "@/client"
import { RecipeActionsMenu } from "@/components/Recipes/RecipeActionsMenu"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { Separator } from "@/components/ui/separator"
import { Skeleton } from "@/components/ui/skeleton"

function getRecipeQueryOptions(id: string) {
  return {
    queryFn: () => RecipesService.readRecipe({ id }),
    queryKey: ["recipes", id],
  }
}

export const Route = createFileRoute("/_layout/recipes/$id")({
  component: RecipeDetailPage,
  head: () => ({
    meta: [
      {
        title: "Recipe Details - RecAIPe",
      },
    ],
  }),
})

function formatTimeDetail(recipe: RecipePublic): string | undefined {
  const parts: string[] = []
  if (recipe.preparation_time_minutes) {
    parts.push(`${recipe.preparation_time_minutes} min prep`)
  }
  if (recipe.cooking_time_minutes) {
    parts.push(`${recipe.cooking_time_minutes} min cook`)
  }
  return parts.length > 1 ? parts.join(" · ") : undefined
}

function MetaCard({
  icon: Icon,
  label,
  value,
  detail,
  linkIcon,
}: {
  icon: React.ComponentType<{ className?: string }>
  label: string
  value: string
  detail?: string
  linkIcon?: boolean
}) {
  return (
    <Card className="py-4">
      <CardContent className="px-4 py-0">
        <div className="flex items-center gap-2 text-muted-foreground mb-1">
          <Icon className="size-4" />
          <span className="text-xs">{label}</span>
          {linkIcon && <ExternalLink className="size-3 ml-auto" />}
        </div>
        <p className="text-sm font-medium capitalize">{value}</p>
        {detail && (
          <p className="text-xs text-muted-foreground mt-0.5">{detail}</p>
        )}
      </CardContent>
    </Card>
  )
}

function RecipeDetailSkeleton() {
  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center gap-3">
        <Skeleton className="size-9 rounded-md" />
        <Skeleton className="h-8 w-64" />
      </div>
      <Card>
        <CardHeader>
          <Skeleton className="h-6 w-48" />
          <Skeleton className="h-4 w-full mt-2" />
          <div className="flex gap-4 mt-3">
            <Skeleton className="h-5 w-20" />
            <Skeleton className="h-5 w-24" />
            <Skeleton className="h-5 w-16" />
          </div>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="space-y-2">
            {Array.from({ length: 6 }).map((_, i) => (
              <Skeleton key={i} className="h-4 w-full max-w-sm" />
            ))}
          </div>
          <Separator />
          <div className="space-y-3">
            {Array.from({ length: 4 }).map((_, i) => (
              <div key={i} className="flex gap-3">
                <Skeleton className="size-6 rounded-full shrink-0" />
                <Skeleton className="h-4 w-full" />
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

function RecipeDetailContent({ id }: { id: string }) {
  const { data: recipe } = useSuspenseQuery(getRecipeQueryOptions(id))

  const totalTime =
    (recipe.preparation_time_minutes || 0) +
    (recipe.cooking_time_minutes || 0)

  return (
    <div className="flex flex-col gap-6">
      {/* Header */}
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-start gap-3 min-w-0">
          <Button
            variant="ghost"
            size="icon"
            asChild
            className="mt-0.5 shrink-0"
          >
            <Link to="/recipes">
              <ArrowLeft />
            </Link>
          </Button>
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <h1 className="text-2xl font-bold tracking-tight truncate">
                {recipe.title}
              </h1>
              {recipe.favorite && (
                <Star className="size-5 fill-yellow-400 text-yellow-400 shrink-0" />
              )}
            </div>
            {recipe.description && (
              <p className="text-muted-foreground mt-1">
                {recipe.description}
              </p>
            )}
          </div>
        </div>
        <RecipeActionsMenu recipe={recipe} />
      </div>

      {/* Metadata cards */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {totalTime > 0 && (
          <MetaCard
            icon={Clock}
            label="Total Time"
            value={`${totalTime} min`}
            detail={formatTimeDetail(recipe)}
          />
        )}
        {recipe.servings && (
          <MetaCard
            icon={Users}
            label="Servings"
            value={String(recipe.servings)}
          />
        )}
        {recipe.difficulty_level && (
          <MetaCard
            icon={UtensilsCrossed}
            label="Difficulty"
            value={recipe.difficulty_level}
          />
        )}
        {recipe.source_url && (
          <a
            href={recipe.source_url}
            target="_blank"
            rel="noopener noreferrer"
            className="block"
          >
            <MetaCard
              icon={Globe}
              label="Source"
              value="View original"
              linkIcon
            />
          </a>
        )}
      </div>

      {/* Tags */}
      {((recipe.cuisine_tags && recipe.cuisine_tags.length > 0) ||
        (recipe.dietary_tags && recipe.dietary_tags.length > 0)) && (
        <div className="flex flex-wrap gap-1.5">
          {recipe.cuisine_tags?.map((tag) => (
            <Badge key={tag} variant="secondary">
              <UtensilsCrossed className="size-3 mr-1" />
              {tag}
            </Badge>
          ))}
          {recipe.dietary_tags?.map((tag) => (
            <Badge key={tag} variant="outline">
              <Leaf className="size-3 mr-1" />
              {tag}
            </Badge>
          ))}
        </div>
      )}

      {/* Main content */}
      <div className="grid gap-6 lg:grid-cols-[1fr_2fr]">
        {/* Ingredients column */}
        {recipe.ingredients && recipe.ingredients.length > 0 && (
          <Card>
            <CardHeader>
              <CardTitle className="text-sm uppercase tracking-wider text-muted-foreground">
                Ingredients ({recipe.ingredients.length})
              </CardTitle>
            </CardHeader>
            <CardContent>
              <ul className="space-y-2">
                {recipe.ingredients.map((ing) => (
                  <li
                    key={ing.id}
                    className="flex items-start gap-2.5 text-sm"
                  >
                    <Check className="size-4 text-primary mt-0.5 shrink-0" />
                    <span>
                      {ing.quantity != null && (
                        <span className="font-medium">{ing.quantity}</span>
                      )}{" "}
                      {ing.unit && (
                        <span className="text-muted-foreground">
                          {ing.unit}
                        </span>
                      )}{" "}
                      {ing.ingredient_name}
                      {ing.notes && (
                        <span className="text-muted-foreground">
                          {" "}
                          ({ing.notes})
                        </span>
                      )}
                    </span>
                  </li>
                ))}
              </ul>
            </CardContent>
          </Card>
        )}

        {/* Instructions column */}
        {recipe.instructions && recipe.instructions.length > 0 && (
          <Card>
            <CardHeader>
              <CardTitle className="text-sm uppercase tracking-wider text-muted-foreground">
                Instructions ({recipe.instructions.length} steps)
              </CardTitle>
            </CardHeader>
            <CardContent>
              <ol className="space-y-4">
                {recipe.instructions.map((inst) => (
                  <li key={inst.id} className="flex gap-3">
                    <span className="flex size-7 shrink-0 items-center justify-center rounded-full bg-primary/10 text-xs font-semibold text-primary mt-0.5">
                      {inst.step_number}
                    </span>
                    <div className="flex-1">
                      <p className="text-sm leading-relaxed">
                        {inst.instruction_text}
                      </p>
                      {inst.duration_minutes && (
                        <p className="text-xs text-muted-foreground mt-1 flex items-center gap-1">
                          <Clock className="size-3" />
                          {inst.duration_minutes} min
                        </p>
                      )}
                    </div>
                  </li>
                ))}
              </ol>
            </CardContent>
          </Card>
        )}
      </div>

      {/* Notes */}
      {recipe.user_notes && (
        <Card>
          <CardHeader>
            <CardTitle className="text-sm uppercase tracking-wider text-muted-foreground">
              Notes
            </CardTitle>
          </CardHeader>
         <CardContent>
            <p className="text-sm whitespace-pre-wrap">{recipe.user_notes}</p>
          </CardContent>
        </Card>
      )}
    </div>
  )
}

function RecipeDetailPage() {
  const { id } = Route.useParams()
  return (
    <Suspense fallback={<RecipeDetailSkeleton />}>
      <RecipeDetailContent id={id} />
    </Suspense>
  )
}
