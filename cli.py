import argparse
import sys
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeRemainingColumn, TransferSpeedColumn
from rich.console import Console
from sync_core import SyncEngine

def main():
    parser = argparse.ArgumentParser(description="TNAS Copy Tool CLI")
    parser.add_argument("--source", required=True, help="Source folder path")
    parser.add_argument("--dest", required=True, help="Destination folder path")
    parser.add_argument("--user", help="Username for network share")
    parser.add_argument("--password", help="Password for network share")
    
    args = parser.parse_args()
    
    console = Console()
    engine = SyncEngine()
    
    console.print(f"[bold blue]Starting Copy Tool[/bold blue]")
    console.print(f"Source: {args.source}")
    console.print(f"Destination: {args.dest}")
    
    # Authenticate if needed
    if args.user and args.password:
        with console.status("[yellow]Authenticating...[/yellow]"):
            if not engine.connect_share(args.dest, args.user, args.password):
                console.print("[bold red]Authentication failed![/bold red]")
                sys.exit(1)
            console.print("[green]Authentication successful![/green]")

    # Scan Phase
    total_files = 0
    total_bytes = 0
    with console.status("[yellow]Scanning source files...[/yellow]") as status:
        try:
            total_files, total_bytes = engine.scan_source(args.source)
            console.print(f"[green]Scan complete:[/green] {total_files} files, {total_bytes / (1024*1024):.2f} MB")
        except Exception as e:
            console.print(f"[bold red]Error scanning source:[/bold red] {e}")
            sys.exit(1)

    if total_files == 0:
        console.print("[yellow]No files to copy.[/yellow]")
        sys.exit(0)

    # Copy Phase
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        "[progress.percentage]{task.percentage:>3.0f}%",
        TransferSpeedColumn(),
        TimeRemainingColumn(),
        console=console
    ) as progress:
        task_id = progress.add_task("[cyan]Copying...", total=total_bytes)
        
        def callback(event_type, data):
            if event_type == "progress":
                progress.update(task_id, completed=data['bytes'], description=f"[cyan]Copying: {data['current']}")
            elif event_type == "error":
                progress.console.print(f"[red]Error copying {data['file']}: {data['error']}[/red]")
            # We could print success too, but it might spam the console. 
            # Let's simple keep the progress bar clean.
            
        engine.copy_files(args.source, args.dest, callback)

    console.print("[bold green]Copy Completed Successfully![/bold green]")

if __name__ == "__main__":
    main()
