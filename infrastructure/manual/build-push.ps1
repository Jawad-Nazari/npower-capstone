# Step 6: build the 3 quiz images and push them to ECR.
# Run from the my-repo folder:
#   powershell -ExecutionPolicy Bypass -File infrastructure\manual\build-push.ps1 v1
param([string]$Tag = "v1")

$Region  = "us-east-1"
function Check($what) { if ($LASTEXITCODE -ne 0) { Write-Host "FAILED: $what" -ForegroundColor Red; exit 1 } }

$Account = aws sts get-caller-identity --query Account --output text; Check "get AWS account (run 'aws login'?)"
$Registry = "$Account.dkr.ecr.$Region.amazonaws.com"
Write-Host "Registry: $Registry   Tag: $Tag" -ForegroundColor Cyan

aws ecr get-login-password --region $Region | docker login --username AWS --password-stdin $Registry; Check "docker login to ECR"

# name in ECR         build arguments
$images = @(
  @{ Repo = "quiz-questions-api"; Args = @("-f", "Dockerfile", "--build-arg", "SERVICE=questions-api") },
  @{ Repo = "quiz-scoring-api";   Args = @("-f", "Dockerfile", "--build-arg", "SERVICE=scoring-api") },
  @{ Repo = "quiz-frontend";      Args = @("-f", "infrastructure/cloudformation/frontend.Dockerfile") }
)

foreach ($img in $images) {
  $uri = "$Registry/$($img.Repo):$Tag"
  Write-Host "`n=== Building $uri" -ForegroundColor Cyan
  docker build --platform linux/amd64 @($img.Args) -t $uri .; Check "build $($img.Repo)"
  Write-Host "=== Pushing $uri" -ForegroundColor Cyan
  docker push $uri; Check "push $($img.Repo)"
}
Write-Host "`nDone: 3 images pushed with tag '$Tag'." -ForegroundColor Green
