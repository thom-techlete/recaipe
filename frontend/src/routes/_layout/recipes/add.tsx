import { createFileRoute, Link } from "@tanstack/react-router"
import { ArrowLeft, FileText, Globe, Pencil } from "lucide-react"

import { Button } from "@/components/ui/button"
import {
  Card,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"

export const Route = createFileRoute("/_layout/recipes/add")({
  component: AddRecipeHub,
  head: () => ({
    meta: [
      {
        title: "Add Recipe - RecAIPe",
      },
    ],
  }),
})

const methods = [
  {
    title: "From Text",
    description:
      "Paste a recipe from any source and let AI extract the ingredients and instructions.",
    icon: FileText,
    to: "/recipes/add-from-text" as const,
    available: true,
  },
  {
    title: "From URL",
    description:
      "Import a recipe from any website. Automatically detects structured data or uses AI extraction.",
    icon: Globe,
    to: "/recipes/add-from-url" as const,
    available: true,
  },
  {
    title: "Manual Entry",
    description:
      "Enter your own recipe details by hand — title, ingredients, instructions, and more.",
    icon: Pencil,
    to: "/recipes" as const,
    available: true,
  },
]

function AddRecipeHub() {
  return (
    <div className="flex flex-col gap-6">
      {/* Header */}
      <div className="flex items-center gap-3">
        <Button variant="ghost" size="icon" asChild>
          <Link to="/recipes">
            <ArrowLeft />
          </Link>
        </Button>
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Add Recipe</h1>
          <p className="text-muted-foreground">
            Choose how you'd like to add a recipe
          </p>
        </div>
      </div>

      {/* Method cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {methods.map((method) => (
          <Link key={method.title} to={method.to} className="group">
            <Card className="h-full transition-all duration-200 hover:shadow-md hover:border-primary/30 group-hover:-translate-y-0.5 cursor-pointer">
              <CardHeader>
                <div className="flex items-center gap-3">
                  <div className="rounded-lg bg-primary/10 p-2.5">
                    <method.icon className="size-5 text-primary" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <CardTitle className="text-base">{method.title}</CardTitle>
                  </div>
                </div>
                <CardDescription className="mt-2">
                  {method.description}
                </CardDescription>
              </CardHeader>
            </Card>
          </Link>
        ))}
      </div>
    </div>
  )
}
