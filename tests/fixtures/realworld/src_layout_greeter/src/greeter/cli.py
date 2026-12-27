import typer

app = typer.Typer()


@app.command()
def greet(name: str = "friend", times: int = 1):
    for _ in range(times):
        print(f"Good morning, {name}!")


def main():
    app()
