"""Add/Edit Game configuration dialog."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ..models import Game, RunnerType
from ..storage import LibraryStorage


def parse_env_text(text: str) -> dict[str, str]:
    """Parse KEY=VALUE lines into a dictionary, ignoring blank/comment lines."""
    env: dict[str, str] = {}
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        if key.strip():
            env[key.strip()] = value.strip()
    return env


def format_env_text(env_vars: dict[str, str]) -> str:
    """Format an environment dictionary as KEY=VALUE lines."""
    return "\n".join(f"{k}={v}" for k, v in env_vars.items())


class GameDialog(QDialog):
    """Dialog for adding or editing a Game entry."""

    def __init__(
        self,
        storage: LibraryStorage,
        game: Game | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.storage = storage
        self.editing_game = game
        self.setWindowTitle("Edit Game" if game else "Add Game")
        self.setMinimumWidth(520)
        self._build_ui()
        if game is not None:
            self._populate(game)

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        tabs = QTabWidget()

        # --- Tab 1: General ---
        general_tab = QWidget()
        gen_form = QFormLayout(general_tab)

        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("e.g. Celeste")
        gen_form.addRow("Title:", self.title_edit)

        self.exe_edit = QLineEdit()
        self.exe_edit.setPlaceholderText("/path/to/game.exe or /path/to/game.x86_64")
        exe_row = self._browse_row(self.exe_edit, self._browse_executable)
        gen_form.addRow("Executable:", exe_row)

        self.cwd_edit = QLineEdit()
        self.cwd_edit.setPlaceholderText("Optional (defaults to executable folder)")
        cwd_row = self._browse_row(self.cwd_edit, self._browse_cwd)
        gen_form.addRow("Working Dir:", cwd_row)

        self.cover_edit = QLineEdit()
        self.cover_edit.setPlaceholderText("Optional path to .png / .jpg cover art")
        cover_row = self._browse_row(self.cover_edit, self._browse_cover)
        gen_form.addRow("Cover Image:", cover_row)

        self.favorite_chk = QCheckBox("Mark as Favorite")
        gen_form.addRow("", self.favorite_chk)

        tabs.addTab(general_tab, "General")

        # --- Tab 2: Runner & Prefix ---
        runner_tab = QWidget()
        run_form = QFormLayout(runner_tab)

        self.runner_combo = QComboBox()
        for rt in RunnerType:
            self.runner_combo.addItem(rt.label, rt.value)
        self.runner_combo.currentIndexChanged.connect(self._on_runner_changed)
        run_form.addRow("Runner:", self.runner_combo)

        self.prefix_edit = QLineEdit()
        self.prefix_edit.setPlaceholderText("Leave empty for automatic per-game prefix")
        prefix_row = self._browse_row(self.prefix_edit, self._browse_prefix)
        run_form.addRow("WINEPREFIX:", prefix_row)

        self.proton_edit = QLineEdit()
        self.proton_edit.setPlaceholderText("Optional PROTONPATH (e.g. ~/.steam/root/compatibilitytools.d/GE-Proton)")
        proton_row = self._browse_row(self.proton_edit, self._browse_proton)
        run_form.addRow("Proton Path:", proton_row)

        self.umu_id_edit = QLineEdit("umu-default")
        run_form.addRow("UMU GAMEID:", self.umu_id_edit)

        self.wine_bin_edit = QLineEdit("wine")
        run_form.addRow("Wine Binary:", self.wine_bin_edit)

        tabs.addTab(runner_tab, "Runner")

        # --- Tab 3: Launch Options ---
        opts_tab = QWidget()
        opts_form = QFormLayout(opts_tab)

        self.gamemode_chk = QCheckBox("Enable GameMode (gamemoderun)")
        opts_form.addRow("", self.gamemode_chk)

        self.mangohud_chk = QCheckBox("Enable MangoHud overlay (mangohud)")
        opts_form.addRow("", self.mangohud_chk)

        self.args_edit = QLineEdit()
        self.args_edit.setPlaceholderText("e.g. -windowed -noborder")
        opts_form.addRow("Launch Args:", self.args_edit)

        self.env_edit = QPlainTextEdit()
        self.env_edit.setPlaceholderText("DXVK_HUD=fps\nPROTON_ENABLE_NVAPI=1")
        self.env_edit.setFixedHeight(110)
        opts_form.addRow(QLabel("Env Vars\n(KEY=VALUE):"), self.env_edit)

        tabs.addTab(opts_tab, "Launch Options")
        root.addWidget(tabs)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

        self._on_runner_changed()

    def _browse_row(self, line_edit: QLineEdit, callback) -> QWidget:
        container = QWidget()
        row = QHBoxLayout(container)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(line_edit, 1)
        btn = QPushButton("Browse...")
        btn.clicked.connect(callback)
        row.addWidget(btn)
        return container

    def _browse_executable(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Game Executable",
            "",
            "Executables (*.exe *.AppImage *.sh *.x86_64 *.x86);;All Files (*)",
        )
        if path:
            self.exe_edit.setText(path)
            p = Path(path)
            if not self.title_edit.text().strip():
                self.title_edit.setText(p.stem.replace("_", " "))
            if p.suffix.lower() == ".exe":
                idx = self.runner_combo.findData(RunnerType.UMU_PROTON.value)
            else:
                idx = self.runner_combo.findData(RunnerType.NATIVE.value)
            if idx >= 0:
                self.runner_combo.setCurrentIndex(idx)

    def _browse_cwd(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Select Working Directory")
        if path:
            self.cwd_edit.setText(path)

    def _browse_cover(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Cover Image",
            "",
            "Images (*.png *.jpg *.jpeg *.webp);;All Files (*)",
        )
        if path:
            self.cover_edit.setText(path)

    def _browse_prefix(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Select WINEPREFIX Directory")
        if path:
            self.prefix_edit.setText(path)

    def _browse_proton(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Select Proton Directory")
        if path:
            self.proton_edit.setText(path)

    def _on_runner_changed(self) -> None:
        runner = self.runner_combo.currentData()
        is_windows = runner in (RunnerType.UMU_PROTON.value, RunnerType.WINE.value)
        is_umu = runner == RunnerType.UMU_PROTON.value
        is_wine = runner == RunnerType.WINE.value

        self.prefix_edit.setEnabled(is_windows)
        self.proton_edit.setEnabled(is_umu)
        self.umu_id_edit.setEnabled(is_umu)
        self.wine_bin_edit.setEnabled(is_wine)

    def _populate(self, game: Game) -> None:
        self.title_edit.setText(game.title)
        self.exe_edit.setText(game.executable)
        self.cwd_edit.setText(game.working_dir)
        self.cover_edit.setText(game.cover_image)
        self.favorite_chk.setChecked(game.favorite)

        idx = self.runner_combo.findData(game.runner)
        if idx >= 0:
            self.runner_combo.setCurrentIndex(idx)

        self.prefix_edit.setText(game.wine_prefix)
        self.proton_edit.setText(game.proton_path)
        self.umu_id_edit.setText(game.umu_id or "umu-default")
        self.wine_bin_edit.setText(game.wine_binary or "wine")
        self.gamemode_chk.setChecked(game.use_gamemode)
        self.mangohud_chk.setChecked(game.use_mangohud)
        self.args_edit.setText(game.launch_args)
        self.env_edit.setPlainText(format_env_text(game.env_vars))
        self._on_runner_changed()

    def _on_accept(self) -> None:
        if not self.title_edit.text().strip():
            QMessageBox.warning(self, "Validation Error", "Please enter a game title.")
            return
        if not self.exe_edit.text().strip():
            QMessageBox.warning(self, "Validation Error", "Please select an executable.")
            return
        self.accept()

    def build_game(self) -> Game:
        """Return a Game instance populated from the dialog fields."""
        base = self.editing_game
        kwargs = dict(
            title=self.title_edit.text().strip(),
            executable=self.exe_edit.text().strip(),
            working_dir=self.cwd_edit.text().strip(),
            runner=self.runner_combo.currentData(),
            wine_prefix=self.prefix_edit.text().strip(),
            proton_path=self.proton_edit.text().strip(),
            umu_id=self.umu_id_edit.text().strip() or "umu-default",
            wine_binary=self.wine_bin_edit.text().strip() or "wine",
            launch_args=self.args_edit.text().strip(),
            env_vars=parse_env_text(self.env_edit.toPlainText()),
            use_gamemode=self.gamemode_chk.isChecked(),
            use_mangohud=self.mangohud_chk.isChecked(),
            cover_image=self.cover_edit.text().strip(),
            favorite=self.favorite_chk.isChecked(),
        )
        if base is not None:
            return Game(
                id=base.id,
                playtime_seconds=base.playtime_seconds,
                last_played=base.last_played,
                created_at=base.created_at,
                **kwargs,
            )
        return Game(**kwargs)
