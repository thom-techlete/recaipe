import { useSuspenseQuery } from "@tanstack/react-query"
import { createFileRoute, Link } from "@tanstack/react-router"
import { BookOpen, Plus } from "lucide-react"
import { Suspense } from "react"

import { RecipesService } from "@/client"
import { DataTable } from "@/components/Common/DataTable"
import PendingRecipes from "@/components/Pending/PendingRecipes"
import { columns } from "@/components/Recipes/columns"
import { Button } from "@/components/ui/button"

function getRecipesQueryOptions() {
  return {
    queryFn: () => RecipesService.readRecipes({ skip: 0, limit: 100 }),
    queryKey: ["recipes"],
  }
}

export const Route = createFileRoute("/_layout/recipes/")({
  component: RecipesList,
  head: () => ({
    meta: [
      {
        title: "Recipes - RecAIPe",
      },
    ],
  }),
})

function RecipesTableContent() {
  const { data: recipes } = useSuspenseQuery(getRecipesQueryOptions())

  if (recipes.data.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center text-center py-12">
        <div className="rounded-full bg-muted p-4 mb-4">
          <BookOpen className="h-8 w-8 text-muted-foreground" />
        </div>
        <h3 className="text-lg font-semibold">
          You don't have any recipes yet
        </h3>
        <p className="text-muted-foreground mb-4">
          Add your first recipe to get started
        </p>
        <Button asChild>
          <Link to="/recipes/add">
            <Plus className="mr-2" />
            Add Recipe
          </Link>
        </Button>
      </div>
    )
  }

  return <DataTable columns={columns} data={recipes.data} />
}

function RecipesTable() {
  return (
    <Suspense fallback={<PendingRecipes />}>
      <RecipesTableContent />
    </Suspense>
  )
}

function RecipesList() {
  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Recipes</h1>
          <p className="text-muted-foreground">
            Create and manage your recipes
          </p>
        </div>
        <Button asChild>
          <Link to="/recipes/add">
            <Plus className="mr-2" />
            Add Recipe
          </Link>
        </Button>
      </div>
      <RecipesTable />
    </div>
  )
}
