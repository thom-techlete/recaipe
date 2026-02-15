import { Loader2 } from "lucide-react"

interface ExtractionProgressProps {
  message?: string
}

const ExtractionProgress = ({
  message = "Extracting recipe…",
}: ExtractionProgressProps) => {
  return (
    <div className="flex flex-col items-center justify-center gap-4 py-12">
      <div className="relative">
        <div className="absolute inset-0 rounded-full bg-primary/20 animate-ping" />
        <div className="relative rounded-full bg-primary/10 p-4">
          <Loader2 className="size-8 text-primary animate-spin" />
        </div>
      </div>
      <div className="text-center">
        <p className="text-sm font-medium text-foreground">{message}</p>
        <p className="text-xs text-muted-foreground mt-1">
          This may take a few seconds
        </p>
      </div>
    </div>
  )
}

export default ExtractionProgress
