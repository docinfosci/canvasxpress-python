import json
import subprocess
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

import canvasxpress.render.image as image
from canvasxpress.canvas import CanvasXpress
from canvasxpress.render.context import temp_directory
from canvasxpress.render.image import (
    PNG_IMAGE,
    SVG_IMAGE,
    CXImage,
    CXImageExportUnavailable,
    get_nodejs_path,
    install_cx_in_nodejs,
    node_directory,
    nodejs_modules_path,
    render_html_as_image,
)

cx_example = CanvasXpress(
    render_to="area2",
    data={
        "y": {
            "data": [
                # fmt: off
                [9181, 9336, 9502, 9645, 9791, 9944, 10092, 10220, 10364, 10509, 10671, 10796, 10915, 11082, 11244,
                 11347, 11442, 11527, 11606, 11536, 11631, 11879, 12031, 12119, 12269, 12316, 12189, 12111, 11978,
                 11734, 11372, 11179, 10903, 10612, 10331, 10170, 10044, 10009, 10176, 10418, 10579, 10850, 11301,
                 12016, 12524, 12979, 13244, 14406, 14919, 15607, 16331, 17252, 17228, 17548, 17962, 18467, 18895,
                 19379, 19768, 20175, 20341, 20522, 20469, 20342, 20165, 19824, 19208, 18563, 17913, 17376, 17166,
                 17244, 17101, 16851, 16487, 16121, 15617, 15564, 15735, 16063, 16451, 16893, 17228, 17547, 17695,
                 17842, 17963, 18052, 18195, 18508, 18856, 19208, 19528, 19729, 19777, 19627, 19408, 19233, 19145,
                 19136, 19212, 19364, 19609],
                [16966, 17158, 17360, 17524, 17697, 17888, 18067, 18240, 18440, 18670, 18950, 19214, 19503, 19904,
                 20316, 20660, 21008, 21369, 21732, 21849, 22158, 22515, 22788, 23089, 23358, 23614, 23906, 24152,
                 24320, 24470, 24631, 24629, 24614, 24531, 24402, 24213, 23942, 23564, 23146, 22701, 22363, 22089,
                 21823, 21699, 21573, 21599, 21844, 22257, 23089, 23770, 24477, 25055, 26656, 27880, 29092, 30248,
                 31423, 32515, 33322, 34564, 35735, 37031, 37435, 38124, 38783, 39426, 40051, 40496, 40772, 40884,
                 40772, 40490, 39946, 39309, 38716, 38240, 37759, 37034, 36220, 35392, 34839, 34360, 34103, 33922,
                 33788, 33692, 33572, 33807, 34255, 34714, 35290, 36037, 36677, 37367, 38026, 38645, 39296, 39855,
                 40335, 40819, 41077, 41118, 41037],
                [14951, 15242, 15555, 15858, 16178, 16526, 16864, 17184, 17526, 17871, 18212, 18355, 18477, 18649,
                 18796, 18844, 18872, 18836, 18071, 18465, 18821, 19140, 19402, 19798, 20314, 20691, 21037, 21430,
                 21811, 22151, 22487, 22617, 22716, 22820, 22963, 23130, 23309, 23487, 23655, 23819, 24033, 24074,
                 24093, 24065, 23999, 23705, 23382, 23122, 22866, 22570, 22260, 22018, 21796, 21658, 21641, 21667,
                 21869, 22311, 23162, 23988, 24576, 25242, 26909, 28223, 29519, 30773, 32012, 33196, 34090, 35236,
                 36535, 37948, 38449, 39240, 40017, 40812, 41520, 42039, 42442, 42699, 42497, 42204, 41644, 41020,
                 40460, 39992, 39557, 38890, 38151, 37391, 36922, 36504, 36434, 36464, 36532, 36674, 36797, 37308,
                 38007, 38676, 39357, 39982, 40590],
                [12161, 12442, 12737, 13019, 13315, 13631, 13952, 14257, 14585, 14923, 15274, 15530, 15772, 16070,
                 16370, 16580, 16776, 16913, 16445, 16912, 17416, 17747, 17924, 18231, 18557, 18720, 18867, 18948,
                 18953, 18941, 19039, 19242, 19484, 19750, 20022, 20275, 20505, 20723, 20953, 21176, 21446, 21691,
                 21911, 22194, 22511, 22734, 22954, 23236, 23494, 23729, 23932, 24085, 24197, 24233, 24233, 24175,
                 24015, 23737, 23430, 23169, 22919, 22692, 22494, 22410, 22396, 22465, 22725, 23156, 23990, 24681,
                 25323, 25958, 27623, 28939, 30225, 31471, 32759, 33998, 34963, 36203, 37429, 38900, 39418, 40208,
                 40962, 41696, 42372, 42841, 43130, 43236, 43216, 43224, 42997, 42653, 42330, 42052, 41809, 41345,
                 40757, 40178, 39857, 39815, 39928],
                [9273, 9504, 9745, 9974, 10211, 10461, 10705, 10945, 11202, 11471, 11759, 12003, 12252, 12562, 12875,
                 13130, 13388, 13647, 13879, 14008, 14382, 14665, 14823, 15066, 15337, 15576, 15847, 16172, 16540,
                 16921, 17270, 17412, 17504, 17569, 17640, 17712, 17783, 17866, 18001, 18178, 18422, 18692, 18950,
                 19226, 19505, 19787, 20073, 20421, 20794, 21187, 21557, 21833, 22109, 22359, 22571, 22818, 23160,
                 23496, 23693, 24023, 24221, 24392, 24519, 24584, 24562, 24447, 24276, 24038, 23731, 23383, 23150,
                 22978, 22859, 22810, 22826, 22831, 23093, 23563, 24437, 25176, 25805, 26394, 28030, 29267, 30503,
                 31691, 33009, 34227, 35181, 36415, 37783, 39329, 39976, 40912, 41819, 42711, 43552, 44229, 44748,
                 45077, 45154, 45141, 44917],
                [6437, 6606, 6788, 6964, 7150, 7350, 7554, 7755, 7974, 8204, 8454, 8657, 8875, 9135, 9398, 9618, 9846,
                 10068, 10293, 10402, 10505, 10721, 10899, 11068, 11278, 11521, 11786, 12092, 12430, 12761, 13096,
                 13296, 13481, 13684, 13933, 14208, 14495, 14785, 15077, 15336, 15555, 15759, 15976, 16199, 16419,
                 16642, 16820, 16970, 17107, 17260, 17400, 17623, 17881, 18171, 18501, 18824, 19143, 19513, 19857,
                 20262, 20578, 20875, 21124, 21346, 21580, 21839, 22125, 22440, 22758, 23047, 23317, 23519, 23687,
                 23807, 23809, 23756, 23622, 23370, 23174, 22942, 22743, 22580, 22425, 22356, 22386, 22460, 22659,
                 23096, 23949, 24633, 25207, 25820, 27548, 28864, 30153, 31480, 32800, 34178, 35232, 36578, 38052,
                 39228, 40084],
                [4026, 4122, 4220, 4313, 4410, 4517, 4621, 4724, 4840, 4964, 5101, 5234, 5372, 5542, 5711, 5866, 6026,
                 6194, 6356, 6456, 6619, 6791, 6951, 7165, 7387, 7605, 7805, 8003, 8178, 8315, 8477, 8735, 8992, 9249,
                 9502, 9739, 9949, 10132, 10310, 10487, 10694, 10959, 11220, 11472, 11719, 11988, 12244, 12528, 12824,
                 13145, 13364, 13654, 13918, 14135, 14350, 14586, 14815, 14973, 15139, 15401, 15625, 15847, 16131,
                 16436, 16758, 17077, 17408, 17752, 18088, 18390, 18682, 18963, 19211, 19428, 19713, 20045, 20386,
                 20780, 21112, 21448, 21754, 21913, 22030, 22112, 22155, 22135, 21994, 21751, 21513, 21241, 21102,
                 21046, 20998, 21028, 21159, 21320, 21590, 22099, 23011, 23778, 24436, 25315, 26602],
                [3099, 3174, 3256, 3335, 3414, 3505, 3595, 3684, 3779, 3878, 3986, 4074, 4169, 4281, 4401, 4501, 4603,
                 4714, 4826, 4886, 4929, 5080, 5231, 5411, 5609, 5786, 5960, 6127, 6299, 6474, 6705, 6928, 7147, 7363,
                 7582, 7804, 8027, 8258, 8508, 8764, 9031, 9288, 9584, 9867, 10147, 10494, 10828, 11185, 11538, 11921,
                 12362, 12768, 13169, 13582, 14040, 14489, 14902, 15353, 15771, 16248, 16675, 17089, 17457, 17778,
                 18127, 18451, 18755, 19071, 19365, 19680, 20107, 20561, 21020, 21525, 22061, 22696, 23278, 23892,
                 24502, 25134, 25707, 26221, 26787, 27361, 27877, 28415, 29008, 29625, 30123, 30682, 31247, 31812,
                 32356, 32903, 33331, 33769, 34143, 34401, 34619, 34798, 35081, 35352, 35602]
                # fmt: on
            ],
            "vars": ["<5", "5-14", "15-24", "25-34", "35-44", "45-54", "55-64", ">64"],
            "smps": [
                # fmt: off
                "1900", "1901", "1902", "1903", "1904", "1905", "1906", "1907", "1908", "1909", "1910", "1911",
                 "1912", "1913", "1914", "1915", "1916", "1917", "1918", "1919", "1920", "1921", "1922", "1923",
                 "1924", "1925", "1926", "1927", "1928", "1929", "1930", "1931", "1932", "1933", "1934", "1935",
                 "1936", "1937", "1938", "1939", "1940", "1941", "1942", "1943", "1944", "1945", "1946", "1947",
                 "1948", "1949", "1950", "1951", "1952", "1953", "1954", "1955", "1956", "1957", "1958", "1959",
                 "1960", "1961", "1962", "1963", "1964", "1965", "1966", "1967", "1968", "1969", "1970", "1971",
                 "1972", "1973", "1974", "1975", "1976", "1977", "1978", "1979", "1980", "1981", "1982", "1983",
                 "1984", "1985", "1986", "1987", "1988", "1989", "1990", "1991", "1992", "1993", "1994", "1995",
                 "1996", "1997", "1998", "1999", "2000", "2001", "2002"
                # fmt: on
            ],
        }
    },
    config={
        "graphOrientation": "vertical",
        "graphType": "Area",
        "lineType": "spline",
        "objectBorderColor": False,
        "plotBox": True,
        "smpLabelInterval": 20,
        "smpLabelRotate": 45,
        "smpTitle": "Year",
        "subtitle": "gcookbook - uspopage",
        "theme": "CanvasXpress",
        "title": "Age distribution of population in the United States",
        "xAxis": ["<5", "5-14", "15-24", "25-34", "35-44", "45-54", "55-64", ">64"],
        "xAxisTitle": "Number of People (1000's)",
    },
    width=609,
    height=609,
)




@pytest.mark.filterwarnings("ignore::RuntimeWarning")
def test_cx_converst_to_image_base64():
    # Renders for real where Node.js is available, and otherwise produces no images.
    image_renderer = CXImage(cx_example)
    results = image_renderer.render(format=[PNG_IMAGE, SVG_IMAGE])
    for result in results:
        assert isinstance(result, dict)
        assert result.get("id") == cx_example.render_to
        assert isinstance(result.get("image"), dict)
        assert isinstance(result["image"].get("binary"), bytes)
        assert isinstance(result["image"].get("format"), str)


# def test_render_html_as_image():
#     images_found = render_html_as_image(
#         "https://canvasxpress.org/examples/area-1.html",
#         format=PNG_IMAGE,
#     )
#     assert len(images_found) == 1
#     assert images_found[0]["id"] == "area1"


NPM = str(Path("C:/Program Files/nodejs/npm.cmd"))
NODE = str(Path("C:/Program Files/nodejs/node.exe"))


def fake_which(name):
    return {"npm": NPM, "node": NODE}.get(name)


@pytest.fixture
def work_dir(tmp_path, monkeypatch):
    """Points the package working directory at a temporary folder."""
    work = tmp_path / "canvasxpress-python-user"
    work.mkdir()
    monkeypatch.setattr(image, "temp_directory", lambda: work)
    monkeypatch.setattr(image, "CX_NODEJS_PATH", None)
    return work


def fake_npm_install(command, cwd, **kwargs):
    """Simulates npm and Playwright installs by creating the CLI script."""
    if command[1] == "install":
        script = Path(cwd) / "node_modules" / "canvasxpress-cli" / "bin"
        script.mkdir(parents=True)
        (script / "canvasxpress").write_text("require('../')()")
    return MagicMock(returncode=0, stdout=b"")


def install_cli(directory):
    script = directory / "node_modules" / "canvasxpress-cli" / "bin" / "canvasxpress"
    script.parent.mkdir(parents=True)
    script.write_text("require('../')()")
    return script


class TestNodeDirectory:
    def test_under_temp_directory(self, work_dir):
        assert node_directory() == work_dir / "node"

    def test_real_location_is_not_cwd(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        directory = node_directory()
        assert directory.parent == temp_directory()
        assert tmp_path not in directory.parents


class TestInstallCxInNodejs:
    def test_already_installed(self, work_dir):
        install_cli(work_dir / "node")
        with patch("canvasxpress.render.image.subprocess.run") as mock_run:
            assert install_cx_in_nodejs() == work_dir / "node"
        mock_run.assert_not_called()

    def test_installs_into_working_folder_not_cwd(
        self, work_dir, tmp_path, monkeypatch
    ):
        cwd = tmp_path / "project"
        cwd.mkdir()
        monkeypatch.chdir(cwd)
        with patch("canvasxpress.render.image.shutil.which", side_effect=fake_which):
            with patch(
                "canvasxpress.render.image.subprocess.run",
                side_effect=fake_npm_install,
            ) as mock_run:
                directory = install_cx_in_nodejs()

        assert directory == work_dir / "node"
        assert (directory / "package.json").exists()
        assert (
            directory / "node_modules" / "canvasxpress-cli" / "bin" / "canvasxpress"
        ).exists()
        assert list(cwd.iterdir()) == []
        assert [p.name for p in work_dir.iterdir()] == ["node"]

        command = mock_run.call_args_list[0][0][0]
        assert isinstance(command, list)
        assert command[:3] == [NPM, "install", "canvasxpress-cli"]
        staging = Path(mock_run.call_args_list[0][1]["cwd"])
        assert staging.parent == work_dir
        assert command[command.index("--prefix") + 1] == str(staging)
        for call in mock_run.call_args_list:
            assert not call[1].get("shell", False)

    def test_installs_playwright_chromium_when_present(self, work_dir):
        def npm_with_playwright(command, cwd, **kwargs):
            if command[0] == NPM:
                fake_npm_install(command, cwd)
                (Path(cwd) / "node_modules" / "playwright").mkdir()
                (Path(cwd) / "node_modules" / "playwright" / "cli.js").write_text("")
            return MagicMock(returncode=0, stdout=b"")

        with patch("canvasxpress.render.image.shutil.which", side_effect=fake_which):
            with patch(
                "canvasxpress.render.image.subprocess.run",
                side_effect=npm_with_playwright,
            ) as mock_run:
                install_cx_in_nodejs()

        command = mock_run.call_args_list[1][0][0]
        assert command[0] == NODE
        assert command[1].endswith("cli.js")
        assert command[2:] == ["install", "chromium"]

    def test_missing_npm_raises(self, work_dir):
        with patch("canvasxpress.render.image.shutil.which", return_value=None):
            with patch("canvasxpress.render.image.subprocess.run") as mock_run:
                with pytest.raises(CXImageExportUnavailable, match="npm"):
                    install_cx_in_nodejs()
        mock_run.assert_not_called()

    def test_raises_and_cleans_up_when_install_fails(self, work_dir):
        with patch("canvasxpress.render.image.shutil.which", side_effect=fake_which):
            with patch("canvasxpress.render.image.subprocess.run") as mock_run:
                mock_run.return_value = MagicMock(returncode=2, stdout=b"npm boom")
                with pytest.raises(CXImageExportUnavailable, match="npm boom"):
                    install_cx_in_nodejs()
        assert list(work_dir.iterdir()) == []

    def test_raises_on_timeout(self, work_dir):
        with patch("canvasxpress.render.image.shutil.which", side_effect=fake_which):
            with patch("canvasxpress.render.image.subprocess.run") as mock_run:
                mock_run.side_effect = subprocess.TimeoutExpired("npm", 60)
                with pytest.raises(
                    CXImageExportUnavailable, match="Cannot interact with Node"
                ):
                    install_cx_in_nodejs()
        assert list(work_dir.iterdir()) == []

    def test_replaces_unfinished_installation(self, work_dir):
        (work_dir / "node").mkdir()
        (work_dir / "node" / "leftover").write_text("")
        with patch("canvasxpress.render.image.shutil.which", side_effect=fake_which):
            with patch(
                "canvasxpress.render.image.subprocess.run",
                side_effect=fake_npm_install,
            ):
                directory = install_cx_in_nodejs()
        assert not (directory / "leftover").exists()
        assert (directory / "package.json").exists()

    def test_keeps_installation_of_a_concurrent_process(self, work_dir, monkeypatch):
        rename = Path.rename

        def racing_rename(self, target):
            # Another process finishes first, just before this one renames.
            install_cli(Path(target))
            raise OSError("exists")

        monkeypatch.setattr(Path, "rename", racing_rename)
        with patch("canvasxpress.render.image.shutil.which", side_effect=fake_which):
            with patch(
                "canvasxpress.render.image.subprocess.run",
                side_effect=fake_npm_install,
            ):
                directory = install_cx_in_nodejs()
        monkeypatch.setattr(Path, "rename", rename)

        assert directory == work_dir / "node"
        assert [p.name for p in work_dir.iterdir()] == ["node"]


class TestGetNodejsPath:
    def test_builds_path_from_modules_path(self, work_dir):
        script = install_cli(work_dir / "node")
        assert nodejs_modules_path() == work_dir / "node" / "node_modules"
        assert get_nodejs_path() == script

    def test_memoized(self, work_dir):
        install_cli(work_dir / "node")
        first = get_nodejs_path()
        with patch("canvasxpress.render.image.nodejs_modules_path") as modules:
            second = get_nodejs_path()
        modules.assert_not_called()
        assert first == second


def fake_cli(file_names):
    """Simulates the CLI by writing the named files into its -o folder."""

    def run(command, **kwargs):
        output = Path(command[command.index("-o") + 1])
        for name in file_names:
            (output / name).write_bytes(b"fake " + name.encode())
        return MagicMock(returncode=0, stdout=b"")

    return run


class TestRenderHtmlAsImage:
    def test_invalid_width(self):
        with pytest.raises(ValueError, match="width must be an int or None"):
            render_html_as_image("http://example.com", width="600")

    def test_invalid_height(self):
        with pytest.raises(ValueError, match="height must be an int or None"):
            render_html_as_image("http://example.com", height=1.5)

    def test_invalid_format(self):
        with pytest.raises(ValueError, match="format must be one of"):
            render_html_as_image("http://example.com", format="gif")

    def test_success(self, work_dir):
        script = install_cli(work_dir / "node")
        with patch("canvasxpress.render.image.shutil.which", side_effect=fake_which):
            with patch(
                "canvasxpress.render.image.subprocess.run",
                side_effect=fake_cli(["chart.png"]),
            ) as mock_run:
                images = render_html_as_image(
                    "http://example.com/a b.html", width=100, height=200
                )

        assert len(images) == 1
        assert images[0]["id"] == "chart"
        assert images[0]["image"]["binary"] == b"fake chart.png"
        assert images[0]["image"]["format"] == PNG_IMAGE

        command = mock_run.call_args[0][0]
        assert isinstance(command, list)
        assert command[:3] == [NODE, str(script), PNG_IMAGE]
        assert command[3:9] == [
            "-x",
            "100",
            "-y",
            "200",
            "-i",
            "http://example.com/a b.html",
        ]
        assert not mock_run.call_args[1].get("shell", False)
        assert mock_run.call_args[1]["cwd"] == str(work_dir / "node")
        assert mock_run.call_args[1]["env"]["NODE_PATH"] == str(
            work_dir / "node" / "node_modules"
        )
        # The output folder is under the working directory and is removed.
        output = Path(command[command.index("-o") + 1])
        assert output.parent == work_dir
        assert not output.exists()

    def test_list_format(self, work_dir):
        install_cli(work_dir / "node")
        with patch("canvasxpress.render.image.shutil.which", side_effect=fake_which):
            with patch(
                "canvasxpress.render.image.subprocess.run",
                side_effect=fake_cli(["chart.svg"]),
            ):
                images = render_html_as_image("http://example.com", format=[SVG_IMAGE])

        assert len(images) == 1
        assert images[0]["image"]["format"] == SVG_IMAGE

    def test_timeout_returns_empty(self, work_dir):
        install_cli(work_dir / "node")
        with patch("canvasxpress.render.image.shutil.which", side_effect=fake_which):
            with patch("canvasxpress.render.image.subprocess.run") as mock_run:
                mock_run.side_effect = subprocess.TimeoutExpired("canvasxpress", 60)
                images = render_html_as_image("http://example.com")

        assert images == []
        assert [p.name for p in work_dir.iterdir()] == ["node"]

    def test_missing_node_warns_and_returns_empty(self, work_dir):
        with patch("canvasxpress.render.image.shutil.which", return_value=None):
            with pytest.warns(RuntimeWarning, match="not found on the PATH"):
                images = render_html_as_image("http://example.com")
        assert images == []


class TestCXImageRender:
    def test_invalid_format(self):
        image_renderer = CXImage(cx_example)
        with pytest.raises(ValueError, match="format must be one of"):
            image_renderer.render(format="gif")

    def test_success(self, work_dir, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        install_cli(work_dir / "node")
        image_renderer = CXImage(cx_example)
        with patch("canvasxpress.render.image.shutil.which", side_effect=fake_which):
            with patch(
                "canvasxpress.render.image.subprocess.run",
                side_effect=fake_cli(["area2.png"]),
            ) as mock_run:
                results = image_renderer.render()

        assert len(results) == 1
        assert results[0]["id"] == "area2"
        assert results[0]["image"]["binary"] == b"fake area2.png"
        assert results[0]["image"]["format"] == PNG_IMAGE

        command = mock_run.call_args[0][0]
        assert isinstance(command, list)
        assert command[0] == NODE
        # The data and config are passed as whole arguments, without shell quoting.
        data = json.loads(command[command.index("-d") + 1])
        assert data["y"]["vars"][0] == "<5"
        config = json.loads(command[command.index("-c") + 1])
        assert config["graphType"] == "Area"
        assert not mock_run.call_args[1].get("shell", False)
        assert [p.name for p in work_dir.iterdir()] == ["node"]
        assert [p.name for p in tmp_path.iterdir()] == ["canvasxpress-python-user"]

    def test_nonzero_returncode_returns_empty(self, work_dir):
        install_cli(work_dir / "node")
        image_renderer = CXImage(cx_example)
        with patch("canvasxpress.render.image.shutil.which", side_effect=fake_which):
            with patch("canvasxpress.render.image.subprocess.run") as mock_run:
                mock_run.return_value = MagicMock(returncode=1, stdout=b"")
                results = image_renderer.render()

        assert results == []

    def test_missing_node_warns_and_returns_empty(self, work_dir):
        image_renderer = CXImage(cx_example)
        with patch("canvasxpress.render.image.shutil.which", return_value=None):
            with patch("canvasxpress.render.image.subprocess.run") as mock_run:
                with patch("canvasxpress.render.image.CXJSON") as mock_json:
                    with pytest.warns(RuntimeWarning, match="Install Node.js"):
                        results = image_renderer.render()

        assert results == []
        mock_run.assert_not_called()
        # The reproducible JSON detects the platform, which runs programs such
        # as xdg-mime on Linux; none of it is needed without Node.js.
        mock_json.assert_not_called()
