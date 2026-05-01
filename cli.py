"""cli.py

Typer-based CLI entry point for the Binance Futures Testnet Trading Bot.

Usage modes
-----------
1. **Direct flags** – supply all arguments on the command line.
2. **Interactive** – run ``python cli.py`` with no arguments for a guided menu
   powered by ``questionary``.

Example::

    # Market order (direct)
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

    # Interactive
    python cli.py
"""

from __future__ import annotations

from typing import Optional

import questionary
import typer
from binance.exceptions import BinanceAPIException, BinanceRequestException
from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from bot.client import BinanceFuturesClient
from bot.logger import get_logger
from bot.validators import (
    validate_limit_price_present,
    validate_order_type,
    validate_positive_float,
    validate_side,
    validate_stop_price_present,
    validate_symbol,
)

# ── Setup ─────────────────────────────────────────────────────────────────────

app = typer.Typer(
    name="futures-bot",
    help="🤖  Binance USDT-M Futures Testnet Trading Bot",
    add_completion=False,
)
console = Console()
log = get_logger(__name__)


# ── Rich output helpers ───────────────────────────────────────────────────────


def _print_order_confirmation(order: dict) -> None:
    """Render an order response as a Rich formatted table.

    Args:
        order: Raw order dictionary returned by the Binance API.
    """
    table = Table(
        title="✅  Order Confirmed",
        box=box.ROUNDED,
        show_header=True,
        header_style="bold cyan",
        border_style="green",
        min_width=52,
    )
    table.add_column("Field", style="bold white", no_wrap=True)
    table.add_column("Value", style="bright_yellow")

    # Fields to surface from the response (label → response key)
    fields = [
        ("Order ID",      "orderId"),
        ("Symbol",        "symbol"),
        ("Side",          "side"),
        ("Type",          "type"),
        ("Status",        "status"),
        ("Quantity",      "origQty"),
        ("Price",         "price"),
        ("Stop Price",    "stopPrice"),
        ("Time In Force", "timeInForce"),
        ("Update Time",   "updateTime"),
    ]

    for label, key in fields:
        value = str(order.get(key, "—"))
        # Skip empty / zero-ish stop/price fields for cleaner output
        if key in ("price", "stopPrice") and value in ("0", "0.0", "0.00000000"):
            continue
        table.add_row(label, value)

    console.print()
    console.print(table)
    console.print()


def _print_error(message: str) -> None:
    """Print a styled error panel.

    Args:
        message: Human-readable error description.
    """
    console.print(
        Panel(f"[bold red]✖  Error:[/bold red] {message}", border_style="red")
    )


# ── Interactive mode ──────────────────────────────────────────────────────────


def _run_interactive() -> None:
    """Guide the user through order placement with questionary prompts.

    This function is invoked when ``cli.py`` is called with no arguments.
    It mirrors the same validation and execution path as the flag-based mode.
    """
    console.print(
        Panel(
            "[bold cyan]Binance Futures Testnet Bot[/bold cyan]\n"
            "[dim]Interactive order placement — testnet only[/dim]",
            border_style="cyan",
        )
    )

    # ── Gather inputs ─────────────────────────────────────────────────────────
    symbol_raw: str = questionary.text(
        "Trading symbol (e.g. BTCUSDT):",
        default="BTCUSDT",
    ).ask()

    side_raw: str = questionary.select(
        "Order side:",
        choices=["BUY", "SELL"],
    ).ask()

    order_type_raw: str = questionary.select(
        "Order type:",
        choices=["MARKET", "LIMIT", "STOP_LIMIT"],
    ).ask()

    quantity_raw: str = questionary.text(
        "Quantity (e.g. 0.001):",
    ).ask()

    price_raw: Optional[str] = None
    stop_price_raw: Optional[str] = None

    if order_type_raw in ("LIMIT", "STOP_LIMIT"):
        price_raw = questionary.text(
            "Limit price (e.g. 95000.00):",
        ).ask()

    if order_type_raw == "STOP_LIMIT":
        stop_price_raw = questionary.text(
            "Stop trigger price (e.g. 94500.00):",
        ).ask()

    # ── Parse and validate ────────────────────────────────────────────────────
    try:
        symbol = validate_symbol(symbol_raw or "")
        side = validate_side(side_raw or "")
        order_type = validate_order_type(order_type_raw or "")
        quantity = validate_positive_float(float(quantity_raw or 0), "quantity")

        price: Optional[float] = None
        stop_price: Optional[float] = None

        if price_raw:
            price = validate_positive_float(float(price_raw), "price")
        if stop_price_raw:
            stop_price = validate_positive_float(float(stop_price_raw), "stop_price")

        validate_limit_price_present(order_type, price)
        validate_stop_price_present(order_type, stop_price)

    except (ValueError, TypeError) as exc:
        _print_error(str(exc))
        log.error("Validation failed in interactive mode: %s", exc)
        raise typer.Exit(code=1)

    # ── Execute ───────────────────────────────────────────────────────────────
    _execute_order(symbol, side, order_type, quantity, price, stop_price)


# ── Order execution (shared by both modes) ────────────────────────────────────


def _execute_order(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float],
    stop_price: Optional[float],
) -> None:
    """Dispatch the validated order to the appropriate client method.

    Args:
        symbol: Validated trading pair.
        side: Validated order side.
        order_type: Validated order type.
        quantity: Contract quantity.
        price: Limit price (required for LIMIT / STOP_LIMIT).
        stop_price: Stop trigger price (required for STOP_LIMIT).
    """
    log.info(
        "Placing %s %s order | symbol=%s qty=%s price=%s stop=%s",
        side, order_type, symbol, quantity, price, stop_price,
    )

    try:
        client = BinanceFuturesClient()
    except EnvironmentError as exc:
        _print_error(str(exc))
        raise typer.Exit(code=1)

    try:
        if order_type == "MARKET":
            order = client.place_market_order(symbol, side, quantity)

        elif order_type == "LIMIT":
            order = client.place_limit_order(symbol, side, quantity, price)  # type: ignore[arg-type]

        elif order_type == "STOP_LIMIT":
            order = client.place_stop_limit_order(
                symbol, side, quantity, price, stop_price  # type: ignore[arg-type]
            )
        else:
            _print_error(f"Unsupported order type: {order_type}")
            raise typer.Exit(code=1)

        _print_order_confirmation(order)
        log.info("Order placed successfully. orderId=%s", order.get("orderId"))

    except (BinanceAPIException, BinanceRequestException) as exc:
        status_code = getattr(exc, "status_code", "N/A")
        message = getattr(exc, "message", str(exc))
        _print_error(f"[Binance error {status_code}] {message}")
        raise typer.Exit(code=1)


# ── CLI command ───────────────────────────────────────────────────────────────


@app.command()
def main(
    symbol: Optional[str] = typer.Option(
        None,
        "--symbol", "-s",
        help="Trading pair, e.g. BTCUSDT.",
    ),
    side: Optional[str] = typer.Option(
        None,
        "--side",
        help="BUY or SELL.",
    ),
    order_type: Optional[str] = typer.Option(
        None,
        "--type", "-t",
        help="MARKET | LIMIT | STOP_LIMIT.",
    ),
    quantity: Optional[float] = typer.Option(
        None,
        "--quantity", "-q",
        help="Contract quantity to trade.",
    ),
    price: Optional[float] = typer.Option(
        None,
        "--price", "-p",
        help="Limit price (required for LIMIT / STOP_LIMIT).",
    ),
    stop_price: Optional[float] = typer.Option(
        None,
        "--stop-price",
        help="Stop trigger price (required for STOP_LIMIT).",
    ),
) -> None:
    """Place a futures order on the Binance Testnet.

    When called with no flags, launches an interactive guided menu.
    """
    # ── Interactive fallback ──────────────────────────────────────────────────
    if not any([symbol, side, order_type, quantity]):
        _run_interactive()
        return

    # ── Validate flag-based inputs ────────────────────────────────────────────
    try:
        v_symbol = validate_symbol(symbol or "")
        v_side = validate_side(side or "")
        v_type = validate_order_type(order_type or "")
        v_qty = validate_positive_float(quantity or 0.0, "quantity")

        validate_limit_price_present(v_type, price)
        validate_stop_price_present(v_type, stop_price)

        v_price = validate_positive_float(price, "price") if price else None
        v_stop = validate_positive_float(stop_price, "stop_price") if stop_price else None

    except ValueError as exc:
        _print_error(str(exc))
        log.error("Validation error: %s", exc)
        raise typer.Exit(code=1)

    # ── Execute ───────────────────────────────────────────────────────────────
    _execute_order(v_symbol, v_side, v_type, v_qty, v_price, v_stop)


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app()
