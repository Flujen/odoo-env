STEPS = {
    "FETCH_CODE": "Downloading the code",
    "BUILD_IMAGE": "Building the image (the first time takes some minutes)",
    "CREATE_DATABASE": "Creating the database",
    "BACK_UP": "Backing up production",
    "CHECK_BACKUP": "Checking the backup",
    "LOAD_BACKUP": "Loading the backup in a new database",
    "START": "Starting Odoo and waiting until it opens",
}

HISTORY_NOT_WRITTEN = "WARNING: This could not be written in the history ({error}): {line}"

TEXTS = {
    "ALREADY_INITIALIZED": "Production already exists. Nothing was changed.",
    "CANCELLED": "Cancelled. Nothing was changed.",
    "NO_BACKUPS": "There are no backups yet.",
    "NOT_INITIALIZED": "There is no production yet. Run make init first.",
    "INVALID_RELEASE": "The code of the release {release} is not well described.",
    "UNKNOWN_LIBRARY": "The library {library} comes from an address that is not in the "
                       "requirements.txt of the repositories. Add it there or, if it comes from a "
                       "backup, check who changed it. Production was not changed.",
    "INVALID_STATE": "{file} cannot be read: fix it by hand. It says what runs in production.",
    "SITE_NOT_OPEN": "Odoo does not open. If it was a restore, it was undone.",
    "NOT_RECOVERED": "It failed, and not everything could be put back. Check NOW that production "
                     "opens: no data was deleted.",
}
