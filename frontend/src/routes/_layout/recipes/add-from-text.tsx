import { zodResolver } from "@hookform/resolvers/zod"
import { useMutation } from "@tanstack/react-query"
import { createFileRoute, Link } from "@tanstack/react-router"
import { ArrowLeft, FileText, Sparkles } from "lucide-react"
import { useState } from "react"
import { useForm } from "react-hook-form"
import { z } from "zod"

import { type TextExtractionResponse, RecipesService } from "@/client"
import ExtractionProgress from "@/components/Recipes/ExtractionProgress"
import RecipePreview from "@/components/Recipes/RecipePreview"
import { Button } from "@/components/ui/button"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import {
  Form,
  FormControl,
  FormDescription,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from "@/components/ui/form"
import { LoadingButton } from "@/components/ui/loading-button"
import { Textarea } from "@/components/ui/textarea"
import useCustomToast from "@/hooks/useCustomToast"

const formSchema = z.object({
  text: z
    .string()
    .min(10, { message: "Recipe text must be at least 10 characters" })
    .max(50_000, { message: "Text is too long (max 50,000 characters)" }),
})

type FormData = z.infer<typeof formSchema>

export const Route = createFileRoute("/_layout/recipes/add-from-text")({
  component: AddFromText,
  head: () => ({
    meta: [
      {
        title: "Add Recipe from Text - RecAIPe",
      },
    ],
  }),
})

function AddFromText() {
  const [result, setResult] = useState<TextExtractionResponse | null>(null)
  const { showErrorToast } = useCustomToast()

  const form = useForm<FormData>({
    resolver: zodResolver(formSchema),
    mode: "onBlur",
    defaultValues: {
      text: "",
    },
  })

  const mutation = useMutation({
    mutationFn: (data: FormData) =>
      RecipesService.parseText({
        requestBody: { text: data.text, auto_save: false },
      }),
    onSuccess: (data) => {
      setResult(data)
    },
    onError: (err: unknown) => {
      const message =
        err instanceof Error ? err.message : "Failed to extract recipe"
      showErrorToast(message)
    },
  })

  const onSubmit = (data: FormData) => {
    setResult(null)
    mutation.mutate(data)
  }

  const handleReset = () => {
    setResult(null)
    form.reset()
    mutation.reset()
  }

  // Show preview if extraction succeeded
  if (result) {
    return (
      <div className="flex flex-col gap-6">
        <div className="flex items-center gap-3">
          <Button variant="ghost" size="icon" onClick={handleReset}>
            <ArrowLeft />
          </Button>
          <div>
            <h1 className="text-2xl font-bold tracking-tight">
              Review Extracted Recipe
            </h1>
            <p className="text-muted-foreground">
              Review the recipe below and save it to your collection
            </p>
          </div>
        </div>
        <RecipePreview
          extracted={result.extracted}
          extractionMethod="AI Text Extraction"
          onDiscard={handleReset}
        />
      </div>
    )
  }

  return (
    <div className="flex flex-col gap-6">
      {/* Header */}
      <div className="flex items-center gap-3">
        <Button variant="ghost" size="icon" asChild>
          <Link to="/recipes/add">
            <ArrowLeft />
          </Link>
        </Button>
        <div>
          <h1 className="text-2xl font-bold tracking-tight">
            Add Recipe from Text
          </h1>
          <p className="text-muted-foreground">
            Paste your recipe text and let AI extract the details
          </p>
        </div>
      </div>

      {/* Loading state */}
      {mutation.isPending && (
        <Card>
          <CardContent className="pt-6">
            <ExtractionProgress message="Analyzing recipe text with AI…" />
          </CardContent>
        </Card>
      )}

      {/* Input form */}
      {!mutation.isPending && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <FileText className="size-5" />
              Recipe Text
            </CardTitle>
            <CardDescription>
              Paste the full recipe including title, ingredients, and
              instructions. The AI will automatically parse and structure the
              data.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Form {...form}>
              <form
                onSubmit={form.handleSubmit(onSubmit)}
                className="space-y-4"
              >
                <FormField
                  control={form.control}
                  name="text"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Recipe Text</FormLabel>
                      <FormControl>
                        <Textarea
                          placeholder={`Paste your recipe here…\n\nExample:\nClassic Margherita Pizza\n\nIngredients:\n- 2 cups flour\n- 1 cup warm water\n- Fresh mozzarella\n- San Marzano tomatoes\n- Fresh basil\n\nInstructions:\n1. Make the dough…\n2. Prepare the sauce…`}
                          className="min-h-[300px] font-mono text-sm"
                          {...field}
                        />
                      </FormControl>
                      <FormDescription>
                        {field.value.length > 0 && (
                          <span>{field.value.length.toLocaleString()} characters</span>
                        )}
                      </FormDescription>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <div className="flex justify-end gap-3">
                  <Button variant="outline" type="button" asChild>
                    <Link to="/recipes/add">Cancel</Link>
                  </Button>
                  <LoadingButton
                    type="submit"
                    loading={mutation.isPending}
                    disabled={!form.formState.isValid}
                  >
                    <Sparkles className="size-4" />
                    Extract Recipe
                  </LoadingButton>
                </div>
              </form>
            </Form>
          </CardContent>
        </Card>
      )}
    </div>
  )
}
