import type { ColumnDef } from "@tanstack/react-table"
import { Link } from "@tanstack/react-router"
import { Clock, Star, Users } from "lucide-react"

import type { RecipePublic } from "@/client"
import { Badge } from "@/components/ui/badge"
import { cn } from "@/lib/utils"
import { RecipeActionsMenu } from "./RecipeActionsMenu"

export const columns: ColumnDef<RecipePublic>[] = [
  {
    accessorKey: "title",
    header: "Title",
    cell: ({ row }) => (
      <div className="flex flex-col gap-0.5">
        <Link
          to="/recipes/$id"
          params={{ id: row.original.id }}
          className="font-medium hover:text-primary hover:underline underline-offset-4 transition-colors"
        >
          {row.original.title}
        </Link>
        {row.original.cuisine_tags && row.original.cuisine_tags.length > 0 && (
          <div className="flex gap-1">
            {row.original.cuisine_tags.map((tag) => (
              <Badge key={tag} variant="secondary" className="text-xs">
                {tag}
              </Badge>
            ))}
          </div>
        )}
      </div>
    ),
  },
  {
    accessorKey: "description",
    header: "Description",
    cell: ({ row }) => {
      const description = row.original.description
      return (
        <span
          className={cn(
            "max-w-xs truncate block text-muted-foreground",
            !description && "italic",
          )}
        >
          {description || "No description"}
        </span>
      )
    },
  },
  {
    id: "time",
    header: "Time",
    cell: ({ row }) => {
      const prep = row.original.preparation_time_minutes
      const cook = row.original.cooking_time_minutes
      const total = (prep || 0) + (cook || 0)
      if (!total) return <span className="text-muted-foreground">—</span>
      return (
        <div className="flex items-center gap-1 text-muted-foreground">
          <Clock className="size-3.5" />
          <span className="text-sm">{total} min</span>
        </div>
      )
    },
  },
  {
    accessorKey: "servings",
    header: "Servings",
    cell: ({ row }) => {
      const servings = row.original.servings
      if (!servings) return <span className="text-muted-foreground">—</span>
      return (
        <div className="flex items-center gap-1 text-muted-foreground">
          <Users className="size-3.5" />
          <span className="text-sm">{servings}</span>
        </div>
      )
    },
  },
  {
    accessorKey: "favorite",
    header: () => <span className="sr-only">Favorite</span>,
    cell: ({ row }) =>
      row.original.favorite ? (
        <Star className="size-4 fill-yellow-400 text-yellow-400" />
      ) : null,
  },
  {
    id: "actions",
    header: () => <span className="sr-only">Actions</span>,
    cell: ({ row }) => (
      <div className="flex justify-end">
        <RecipeActionsMenu recipe={row.original} />
      </div>
    ),
  },
]
