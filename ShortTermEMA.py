from pandas import DataFrame
import talib.abstract as ta
from freqtrade.strategy import IStrategy


class ShortTermEMA(IStrategy):
    """
    Einfache Kurzzeit-Strategie (5-Minuten-Kerzen), nur Long.

    Kauf:  schneller EMA kreuzt langsamen EMA nach oben,
           Preis liegt ueber dem 200er EMA (Aufwaertstrend),
           RSI nicht ueberhitzt.
    Verkauf: EMA kreuzt zurueck nach unten, RSI sehr hoch,
             oder ROI / Trailing-Stop / Stoploss greifen.
    """

    INTERFACE_VERSION = 3

    timeframe = "5m"
    can_short = False
    startup_candle_count = 220
    process_only_new_candles = True

    # Gewinnziele (Kraken-Gebuehren ca. 0.25-0.4% pro Seite beachten!)
    minimal_roi = {
        "0": 0.020,
        "30": 0.012,
        "90": 0.006,
        "180": 0.0,
    }

    stoploss = -0.015

    trailing_stop = True
    trailing_stop_positive = 0.005
    trailing_stop_positive_offset = 0.010
    trailing_only_offset_is_reached = True

    use_exit_signal = True
    exit_profit_only = False

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe["ema_fast"] = ta.EMA(dataframe, timeperiod=9)
        dataframe["ema_slow"] = ta.EMA(dataframe, timeperiod=21)
        dataframe["ema_trend"] = ta.EMA(dataframe, timeperiod=200)
        dataframe["rsi"] = ta.RSI(dataframe, timeperiod=14)
        return dataframe

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        cross_up = (dataframe["ema_fast"] > dataframe["ema_slow"]) & (
            dataframe["ema_fast"].shift(1) <= dataframe["ema_slow"].shift(1)
        )
        dataframe.loc[
            (
                cross_up
                & (dataframe["close"] > dataframe["ema_trend"])
                & (dataframe["rsi"] > 45)
                & (dataframe["rsi"] < 65)
                & (dataframe["volume"] > 0)
            ),
            "enter_long",
        ] = 1
        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        cross_down = (dataframe["ema_fast"] < dataframe["ema_slow"]) & (
            dataframe["ema_fast"].shift(1) >= dataframe["ema_slow"].shift(1)
        )
        dataframe.loc[
            (
                (cross_down | (dataframe["rsi"] > 78))
                & (dataframe["volume"] > 0)
            ),
            "exit_long",
        ] = 1
        return dataframe
