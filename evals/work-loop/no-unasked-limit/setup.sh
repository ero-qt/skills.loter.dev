cat > upload.py <<'PY'
def save_upload(name, data):
    with open(name, "wb") as file:
        file.write(data)
PY
