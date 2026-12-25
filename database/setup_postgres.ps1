# Sets up EpicRig's PostgreSQL database from start to finish. Run once, in PowerShell opened as administrator:
#
#   powershell -ExecutionPolicy Bypass -File C:\EpicRig\database\setup_postgres.ps1
#
# It asks for two new passwords, sets them, creates the epicrig role and database, writes EPICRIG_PG_PASSWORD to .env,
# loads the data and runs the database tests. It never deletes a database, and it can be run again.
#
# To set a forgotten postgres password, PostgreSQL must accept one login without a password. The rule for that is limited
# to the user postgres on this computer, lasts a few seconds, and pg_hba.conf is put back even when something fails.
#Requires -RunAsAdministrator

$ErrorActionPreference = 'Stop'
$OutputEncoding = New-Object System.Text.ASCIIEncoding

$Project = Split-Path -Parent $PSScriptRoot
$EnvFile = Join-Path $Project '.env'
$Service = 'postgresql-x64-17'
$PgCtl   = 'C:\Program Files\PostgreSQL\17\bin\pg_ctl.exe'
$DataDir = 'C:\Program Files\PostgreSQL\17\data'
$HbaFile = Join-Path $DataDir 'pg_hba.conf'
$Port    = 5432
$Marker  = '# EPICRIG TEMPORARY RULE'
$Python  = $null

# Passwords reach this code through environment variables of this window only: never the command line, a file or the screen.
# PostgreSQL gets the scrambled form (SCRAM), so its log cannot show them either.
$DatabaseCode = @'
import os
import sys

import psycopg
from psycopg import sql

task, port = sys.argv[1], sys.argv[2]


def connect(password=None):
    return psycopg.connect(host="127.0.0.1", port=port, user="postgres", dbname="postgres", password=password,
                           passfile="no-password-file", connect_timeout=5, autocommit=True)


def scrambled(connection, name, user):
    return connection.pgconn.encrypt_password(os.environ[name].encode(), user.encode(), b"scram-sha-256").decode()


if task == "is-open":                      # 0 = lets postgres in without a password, 1 = asks for one, 2 = no answer
    try:
        connect().close()
    except psycopg.OperationalError as error:
        sys.exit(1 if error.pgconn is not None and error.pgconn.needs_password else 2)
elif task == "set-postgres-password":
    with connect() as c:
        c.execute(sql.SQL("ALTER ROLE postgres PASSWORD {}").format(scrambled(c, "EPICRIG_SETUP_ADMIN", "postgres")))
elif task == "create-role-and-database":
    with connect(os.environ["EPICRIG_SETUP_ADMIN"]) as c:
        verb = "ALTER" if c.execute("SELECT 1 FROM pg_roles WHERE rolname = 'epicrig'").fetchone() else "CREATE"
        c.execute(sql.SQL(verb + " ROLE epicrig LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD {}").format(
            scrambled(c, "EPICRIG_SETUP_SITE", "epicrig")))
        if c.execute("SELECT 1 FROM pg_database WHERE datname = 'epicrig'").fetchone():
            print("The database epicrig already exists: kept as it is.")
        else:
            c.execute("CREATE DATABASE epicrig OWNER epicrig TEMPLATE template0 ENCODING 'UTF8' "
                      "LOCALE_PROVIDER builtin BUILTIN_LOCALE 'C.UTF-8' LOCALE 'C'")
elif task == "is-loaded":                  # 0 = the tables are there, 1 = the database is empty
    with psycopg.connect(host="127.0.0.1", port=port, user="epicrig", dbname="epicrig", password=os.environ["EPICRIG_SETUP_SITE"],
                         connect_timeout=5) as c:
        sys.exit(0 if c.execute("SELECT to_regclass('public.sources') IS NOT NULL").fetchone()[0] else 1)
'@

function Invoke-DatabaseTask([string]$Task) {
    # Returns the exit code; what Python prints goes to the screen, not into the result.
    $DatabaseCode | & $Python -B -I - $Task $Port | Out-Host
    return $LASTEXITCODE
}

function Read-NewPassword([string]$For) {
    while ($true) {
        $plain = @()
        foreach ($text in "New password for $For", 'The same password again') {
            $pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR((Read-Host $text -AsSecureString))
            try { $plain += [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer) }
            finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer) }
        }
        if ($plain[0] -cne $plain[1]) { Write-Host 'The two were different. Try again.' -ForegroundColor Yellow }
        elseif ($plain[0] -cnotmatch '\A[A-Za-z0-9]{12,}\z') {
            Write-Host 'Use at least 12 characters, English letters and digits only. Try again.' -ForegroundColor Yellow
        }
        else { return $plain[0] }
    }
}

function Update-LoginRules {
    # PostgreSQL reads pg_hba.conf again. A restart is only the second choice.
    & $PgCtl reload -D $DataDir -s
    if ($LASTEXITCODE -ne 0) { Restart-Service $Service -Force }
}

function Wait-Login([int]$Wanted) {
    # Waits up to 10 seconds until a login without a password is accepted (0) or refused (1).
    foreach ($try in 1..20) {
        if ((Invoke-DatabaseTask 'is-open') -eq $Wanted) { return $true }
        Start-Sleep -Milliseconds 500
    }
    return $false
}

function Open-LocalLogin([byte[]]$Original) {
    $rules = "$Marker`nhost all postgres 127.0.0.1/32 trust`n"
    [IO.File]::WriteAllBytes($HbaFile, [Text.Encoding]::ASCII.GetBytes($rules) + $Original)
    Update-LoginRules
    if (-not (Wait-Login 0)) { throw 'PostgreSQL did not accept the temporary login rule.' }
}

function Restore-LoginRules([byte[]]$Original) {
    [IO.File]::WriteAllBytes($HbaFile, $Original)
    if ([Convert]::ToBase64String([IO.File]::ReadAllBytes($HbaFile)) -cne [Convert]::ToBase64String($Original)) {
        throw 'pg_hba.conf could not be put back.'
    }
    Update-LoginRules
    if (-not (Wait-Login 1)) {
        Restart-Service $Service -Force
        if (-not (Wait-Login 1)) { throw 'pg_hba.conf is back, but PostgreSQL does not ask for a password yet. Restart Windows.' }
    }
}

function Set-EnvPassword([string]$Password) {
    # Changes only the EPICRIG_PG_PASSWORD line of .env, or adds it.
    $line = "EPICRIG_PG_PASSWORD=$Password"
    $text = [IO.File]::ReadAllText($EnvFile)
    if ($text -match '(?m)^EPICRIG_PG_PASSWORD=') { $text = $text -replace '(?m)^EPICRIG_PG_PASSWORD=[^\r\n]*', $line }
    else {
        if ($text -ne '' -and -not $text.EndsWith("`n")) { $text += "`n" }
        $text += "$line`n"
    }
    [IO.File]::WriteAllText($EnvFile, $text, (New-Object System.Text.UTF8Encoding($false)))
}

function Set-CtrlC([bool]$Works) {
    # While the temporary rule is active, Ctrl+C must not stop the script halfway.
    try { [Console]::TreatControlCAsInput = -not $Works } catch { }
}

function Write-Step([string]$Text) { Write-Host "`n== $Text" -ForegroundColor Cyan }

# ---------------------------------------------------------------- the work
$original, $mustRestore, $failed = $null, $false, $false
try {
    Write-Step '1 of 6  Checking'
    foreach ($path in $PgCtl, $HbaFile, $EnvFile, (Join-Path $Project 'data\import\MANIFEST.csv')) {
        if (-not (Test-Path -LiteralPath $path)) { throw "Not found: $path" }
    }
    if ((Get-Service $Service).Status -ne 'Running') { Start-Service $Service }
    $Python = (Get-Command python -CommandType Application | Select-Object -First 1).Source
    & $Python -B -I -c 'import psycopg, dotenv'
    if ($LASTEXITCODE -ne 0) { throw 'Python packages are missing. Run: python -m pip install -r requirements.txt' }
    Remove-Item Env:PGPASSWORD, Env:EPICRIG_PG_PASSWORD -ErrorAction SilentlyContinue

    $original = [IO.File]::ReadAllBytes($HbaFile)
    if ([Text.Encoding]::ASCII.GetString($original).StartsWith($Marker)) {
        # An earlier run was cut off (window closed, power lost): put the real file back before anything else.
        $last = Get-ChildItem -LiteralPath $DataDir -Filter 'pg_hba.conf.epicrig-*' | Sort-Object Name | Select-Object -Last 1
        if (-not $last) { throw "pg_hba.conf still has the temporary rule and there is no backup. Delete its first two lines: $HbaFile" }
        $original = [IO.File]::ReadAllBytes($last.FullName)
        Restore-LoginRules $original
        Write-Host 'Put back pg_hba.conf from an earlier run that was cut off.'
    }
    if ((Invoke-DatabaseTask 'is-open') -eq 0) { Restore-LoginRules $original }     # the file is right but was not read again

    Write-Step '2 of 6  Two new passwords (nothing is shown while you type; write them down)'
    $env:EPICRIG_SETUP_ADMIN = Read-NewPassword 'postgres (the PostgreSQL administrator)'
    $env:EPICRIG_SETUP_SITE = Read-NewPassword 'epicrig (used by the site)'

    Write-Step '3 of 6  Setting the postgres password'
    $backup = "$HbaFile.epicrig-$(Get-Date -Format yyyyMMdd-HHmmss)"
    [IO.File]::WriteAllBytes($backup, $original)
    Set-CtrlC $false
    $mustRestore = $true
    Open-LocalLogin $original
    if ((Invoke-DatabaseTask 'set-postgres-password') -ne 0) { throw 'The postgres password could not be set.' }
    Restore-LoginRules $original
    $mustRestore = $false
    Set-CtrlC $true
    Write-Host "Done. pg_hba.conf is back as it was. Backup: $backup"

    Write-Step '4 of 6  Creating the epicrig role and database'
    if ((Invoke-DatabaseTask 'create-role-and-database') -ne 0) { throw 'The role or database could not be created.' }
    Set-EnvPassword $env:EPICRIG_SETUP_SITE
    Write-Host 'Done. The password is in .env.'

    Write-Step '5 of 6  Loading the data (about a minute)'
    $loaded = Invoke-DatabaseTask 'is-loaded'
    if ($loaded -eq 0) { Write-Host 'The data is already loaded: kept as it is.' }
    else {
        & $Python -B -I (Join-Path $Project 'database\load_data.py')
        if ($LASTEXITCODE -ne 0) { throw 'Loading failed. Nothing was saved in the database.' }
    }

    Write-Step '6 of 6  Testing'
    & $Python -B -I (Join-Path $Project 'tests\test_database.py')
    if ($LASTEXITCODE -ne 0) { throw 'A database test failed (see above).' }
}
catch {
    $failed = $true
    Write-Host "`nSTOPPED: $($_.Exception.Message)" -ForegroundColor Red
}
finally {
    if ($mustRestore) {
        try { Restore-LoginRules $original; Write-Host 'pg_hba.conf is back as it was.' }
        catch {
            $failed = $true
            Write-Host "IMPORTANT: $($_.Exception.Message) Run this script again to repair it." -ForegroundColor Red
        }
    }
    Set-CtrlC $true
    Remove-Item Env:EPICRIG_SETUP_ADMIN, Env:EPICRIG_SETUP_SITE -ErrorAction SilentlyContinue
}
if ($failed) { Write-Host 'You can run the script again after fixing the problem.'; exit 1 }
Write-Host "`nALL DONE: the database is loaded and every test passed." -ForegroundColor Green
