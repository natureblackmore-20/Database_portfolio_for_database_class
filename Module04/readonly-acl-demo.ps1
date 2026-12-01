$ErrorActionPreference = 'Stop'

$database = Join-Path $PSScriptRoot 'edge.db'
$testCopy = Join-Path $PSScriptRoot 'edge-readonly-test.db'

if (-not (Test-Path $database)) {
    throw "$database not found; run setup.sql and triggers.sql first"
}
if (Test-Path $testCopy) {
    throw "$testCopy already exists; inspect it before running this demo"
}

$principal = (whoami).Trim()
Copy-Item -LiteralPath $database -Destination $testCopy

try {
    icacls $testCopy /inheritance:r | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw 'Could not remove inherited ACLs from the test copy'
    }

    icacls $testCopy /grant:r "${principal}:(R)" | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw 'Could not grant read-only access to the test copy'
    }

    $read = sqlite3 -readonly $testCopy 'SELECT COUNT(*) FROM reading;'
    if ($LASTEXITCODE -ne 0) {
        throw 'Read-only SELECT failed'
    }

    $previousPreference = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $write = (& sqlite3 $testCopy 'DELETE FROM reading;' 2>&1 | ForEach-Object {
            $_.ToString()
        }) -join ' '
        $writeExit = $LASTEXITCODE
    }
    finally {
        $ErrorActionPreference = $previousPreference
    }
    if ($writeExit -eq 0 -or $write -notmatch 'attempt to write a readonly database') {
        throw "Expected the ACL to block writes, got exit=$writeExit output=$write"
    }

    Write-Output "Read-only SELECT returned $read reading rows"
    Write-Output 'Default write-capable connection was blocked by the file ACL'
    Write-Output $write
}
finally {
    if (Test-Path $testCopy) {
        icacls $testCopy /grant:r "${principal}:(F)" | Out-Null
        if ($LASTEXITCODE -ne 0) {
            throw 'Could not restore full control on the temporary ACL test copy'
        }
        Remove-Item -LiteralPath $testCopy -Force
    }
}
