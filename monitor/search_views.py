def search_users(request, cursor):
    email = request.GET.get("email", "")
    cursor.execute(f"SELECT id, email FROM users WHERE email = '{email}'")
    return cursor.fetchall()
