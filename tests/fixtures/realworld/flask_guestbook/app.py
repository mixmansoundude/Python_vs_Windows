from flask import Flask, redirect, render_template, request, url_for

app = Flask(__name__)
messages = []


@app.route("/", methods=["GET", "POST"])
def guestbook():
    if request.method == "POST":
        messages.append(request.form["message"])
        return redirect(url_for("guestbook"))
    return render_template("guestbook.html", messages=messages)


if __name__ == "__main__":
    app.run(debug=True)
