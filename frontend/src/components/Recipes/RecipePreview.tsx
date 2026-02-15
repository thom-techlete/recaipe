import { useMutation, useQueryClient } from "@tanstack/react-query"
import {
  Check,
  Clock,
  Leaf,
  ScrollText,
  UtensilsCrossed,
  Users,
} from "lucide-react"
import { useNavigate } from "@tanstack/react-router"

import { type RecipeCreate, RecipesService } from "@/client"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { LoadingButton } from "@/components/ui/loading-button"
import { Separator } from "@/components/ui/separator"
import useCustomToast from "@/hooks/useCustomToast"
import { handleError } from "@/utils"

interface RecipePreviewProps {
  /** The extracted recipe data dict from the API */
  extracted: Record<string, unknown>
  /** Optional: extraction method badge text */
  extractionMethod?: string
  /** Optional: source URL to display */
  sourceUrl?: string
  /** Called after a successful save */
  onSaved?: () => void
  /** Called when user wants to discard */
  onDiscard?: () => void
}

function toStringArray(val: unknown): string[] {
  if (Array.isArray(val)) return val.map(String)
  return []
}

function toIngredients(
  val: unknown,
): Array<{
  ingredient_name: string
  quantity?: number | null
  unit?: string | null
  notes?: string | null
  sequence_order?: number | null
}> {
  if (!Array.isArray(val)) return []
  return val.map((item: Record<string, unknown>, idx: number) => ({
    ingredient_name:
      (item.ingredient_name as string) || (item.name as string) || "Unknown",
    quantity: item.quantity != null ? Number(item.quantity) : null,
    unit: (item.unit as string) || null,
    notes: (item.notes as string) || null,
    sequence_order: idx + 1,
  }))
}

function toInstructions(
  val: unknown,
): Array<{
  step_number: number
  instruction_text: string
  duration_minutes?: number | null
}> {
  if (!Array.isArray(val)) return []
  return val.map((item: Record<string, unknown>, idx: number) => ({
    step_number: item.step_number != null ? Number(item.step_number) : idx + 1,
    instruction_text:
      (item.instruction_text as string) || (item.text as string) || "",
    duration_minutes: item.duration_minutes
      ? Number(item.duration_minutes)
      : null,
  }))
}

const RecipePreview = ({
  extracted,
  extractionMethod,
  sourceUrl,
  onSaved,
  onDiscard,
}: RecipePreviewProps) => {
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  const { showSuccessToast, showErrorToast } = useCustomToast()

  const ingredients = toIngredients(extracted.ingredients)
  const instructions = toInstructions(extracted.instructions)
  const cuisineTags = toStringArray(extracted.cuisine_tags)
  const dietaryTags = toStringArray(extracted.dietary_tags)

  const totalTime =
    (Number(extracted.preparation_time_minutes) || 0) +
    (Number(extracted.cooking_time_minutes) || 0)

  const mutation = useMutation({
    mutationFn: (data: RecipeCreate) =>
      RecipesService.createRecipe({ requestBody: data }),
    onSuccess: () => {
      showSuccessToast("Recipe saved successfully!")
      queryClient.invalidateQueries({ queryKey: ["recipes"] })
      if (onSaved) {
        onSaved()
      } else {
        navigate({ to: "/recipes" })
      }
    },
    onError: handleError.bind(showErrorToast),
  })

  const handleSave = () => {
    const payload: RecipeCreate = {
      title: (extracted.title as string) || "Untitled Recipe",
      description: (extracted.description as string) || undefined,
      source_url: sourceUrl || (extracted.source_url as string) || undefined,
      source_type: sourceUrl ? "url" : "text",
      preparation_time_minutes: extracted.preparation_time_minutes
        ? Number(extracted.preparation_time_minutes)
        : undefined,
      cooking_time_minutes: extracted.cooking_time_minutes
        ? Number(extracted.cooking_time_minutes)
        : undefined,
      servings: extracted.servings ? Number(extracted.servings) : undefined,
      difficulty_level: (extracted.difficulty_level as string) || undefined,
      cuisine_tags: cuisineTags.length > 0 ? cuisineTags : undefined,
      dietary_tags: dietaryTags.length > 0 ? dietaryTags : undefined,
      ingredients: ingredients.length > 0 ? ingredients : undefined,
      instructions: instructions.length > 0 ? instructions : undefined,
    }
    mutation.mutate(payload)
  }

  return (
    <Card>
      <CardHeader>
        <div className="flex items-start justify-between gap-4">
          <div className="flex-1 min-w-0">
            <CardTitle className="text-xl">
              {String(extracted.title || "Untitled Recipe")}
            </CardTitle>
            {extracted.description ? (
              <CardDescription className="mt-1.5 line-clamp-3">
                {String(extracted.description)}
              </CardDescription>
            ) : null}
          </div>
          {extractionMethod && (
            <Badge
              variant="secondary"
              className="shrink-0 text-xs uppercase tracking-wider"
            >
              {extractionMethod}
            </Badge>
          )}
        </div>

        {/* Metadata row */}
        <div className="flex flex-wrap items-center gap-4 text-sm text-muted-foreground mt-2">
          {totalTime > 0 && (
            <div className="flex items-center gap-1.5">
              <Clock className="size-4" />
              <span>{totalTime} min</span>
            </div>
          )}
          {extracted.servings ? (
            <div className="flex items-center gap-1.5">
              <Users className="size-4" />
              <span>{String(extracted.servings)} servings</span>
            </div>
          ) : null}
          {extracted.difficulty_level ? (
            <Badge variant="outline" className="text-xs capitalize">
              {String(extracted.difficulty_level)}
            </Badge>
          ) : null}
        </div>

        {/* Tags */}
        {(cuisineTags.length > 0 || dietaryTags.length > 0) && (
          <div className="flex flex-wrap gap-1.5 mt-2">
            {cuisineTags.map((tag) => (
              <Badge key={tag} variant="secondary" className="text-xs">
                <UtensilsCrossed className="size-3 mr-1" />
                {tag}
              </Badge>
            ))}
            {dietaryTags.map((tag) => (
              <Badge key={tag} variant="outline" className="text-xs">
                <Leaf className="size-3 mr-1" />
                {tag}
              </Badge>
            ))}
          </div>
        )}
      </CardHeader>

      <CardContent className="space-y-6">
        {/* Ingredients */}
        {ingredients.length > 0 && (
          <div>
            <div className="flex items-center gap-2 mb-3">
              <ScrollText className="size-4 text-muted-foreground" />
              <h3 className="font-semibold text-sm uppercase tracking-wider text-muted-foreground">
                Ingredients
              </h3>
              <span className="text-xs text-muted-foreground">
                ({ingredients.length})
              </span>
            </div>
            <ul className="space-y-1.5">
              {ingredients.map((ing, idx) => (
                <li key={idx} className="flex items-start gap-2 text-sm">
                  <Check className="size-4 text-muted-foreground mt-0.5 shrink-0" />
                  <span>
                    {ing.quantity != null && (
                      <span className="font-medium">{ing.quantity}</span>
                    )}{" "}
                    {ing.unit && (
                      <span className="text-muted-foreground">{ing.unit}</span>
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
          </div>
        )}

        {ingredients.length > 0 && instructions.length > 0 && <Separator />}

        {/* Instructions */}
        {instructions.length > 0 && (
          <div>
            <h3 className="font-semibold text-sm uppercase tracking-wider text-muted-foreground mb-3">
              Instructions
            </h3>
            <ol className="space-y-3">
              {instructions.map((inst) => (
                <li key={inst.step_number} className="flex gap-3 text-sm">
                  <span className="flex size-6 shrink-0 items-center justify-center rounded-full bg-primary/10 text-xs font-semibold text-primary">
                    {inst.step_number}
                  </span>
                  <div className="flex-1 pt-0.5">
                    <p>{inst.instruction_text}</p>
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
          </div>
        )}
      </CardContent>

      <Separator />

      <CardFooter className="flex justify-between pt-6">
        <Button
          variant="outline"
          onClick={onDiscard || (() => navigate({ to: "/recipes" }))}
          disabled={mutation.isPending}
        >
          Discard
        </Button>
        <LoadingButton
          onClick={handleSave}
          loading={mutation.isPending}
        >
          Save Recipe
        </LoadingButton>
      </CardFooter>
    </Card>
  )
}

export default RecipePreview
