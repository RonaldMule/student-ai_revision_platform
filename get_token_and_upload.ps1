try {
    # Step 1: Log in and get the access token
    Write-Host "Attempting to log in..."
    $loginResponseJson = Invoke-WebRequest -Uri "http://localhost:8000/api/v1/auth/login/access-token" `
      -Method POST `
      -ContentType "application/x-www-form-urlencoded" `
      -Body "username=test6@example.com&password=string" `
      -ErrorAction Stop
    
    $loginResponse = $loginResponseJson.Content | ConvertFrom-Json
    $accessToken = $loginResponse.access_token
    
    Write-Host "Successfully logged in. Access Token obtained."

    # Step 2: Upload the file using the access token
    Write-Host "Preparing to upload file..."
    $headers = @{
        "Authorization" = "Bearer $accessToken"
    }
    
    $filePath = "d:\student\test1\Secondary Biology 4 Student Textbook.pdf"
    Write-Host "Uploading file: $filePath"

    $uri = "http://localhost:8000/api/v1/content/upload/"
    $client = New-Object System.Net.Http.HttpClient
    $client.DefaultRequestHeaders.Add("Authorization", "Bearer $accessToken")

    $fileBytes = [System.IO.File]::ReadAllBytes($filePath)
    $fileContent = New-Object System.Net.Http.ByteArrayContent(,$fileBytes)
    $fileContent.Headers.ContentType = [System.Net.Http.Headers.MediaTypeHeaderValue]::new('application/octet-stream')

    $multipartContent = New-Object System.Net.Http.MultipartFormDataContent

    # Add file content
    $multipartContent.Add($fileContent, "file", (Get-Item $filePath).Name)

    # Add other form fields
    $multipartContent.Add((New-Object System.Net.Http.StringContent("Secondary Biology Textbook")), "title")
    $multipartContent.Add((New-Object System.Net.Http.StringContent("A textbook for secondary school biology.")), "description")
    $multipartContent.Add((New-Object System.Net.Http.StringContent("pdf")), "content_type")
    $multipartContent.Add((New-Object System.Net.Http.StringContent("true")), "is_public")

    $task = $client.PostAsync($uri, $multipartContent)
    $response = $task.GetAwaiter().GetResult()

    $responseContent = $response.Content.ReadAsStringAsync().GetAwaiter().GetResult()

    if (-not $response.IsSuccessStatusCode) {
        throw "File upload failed with status code $($response.StatusCode): $responseContent"
    }

    Write-Host "File upload successful!"
    Write-Host "Server Response:"
    Write-Host ($responseContent | ConvertFrom-Json | ConvertTo-Json -Depth 100)

    # Step 3: Verify by listing the content
    Write-Host "Verifying upload by listing content..."
    $listResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/content/" `
      -Method GET `
      -Headers $headers `
      -ErrorAction Stop `
      -Verbose
    
    Write-Host "Content list retrieved successfully!"
    Write-Host "Listed Content:"
    Write-Host ($listResponse | ConvertTo-Json -Depth 100)

} catch {
    Write-Host "An error occurred:" -ForegroundColor Red
    Write-Host $_.Exception.ToString() -ForegroundColor Red
    if ($_.Exception.Response) {
        $stream = $_.Exception.Response.GetResponseStream()
        $reader = New-Object System.IO.StreamReader($stream)
        $responseBody = $reader.ReadToEnd()
        Write-Host "Response Body from Server:" -ForegroundColor Yellow
        Write-Host $responseBody -ForegroundColor Yellow
    }
}
