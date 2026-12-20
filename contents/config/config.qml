import org.kde.plasma.configuration 2.0
import "../ui/i18n.js" as I18n

ConfigModel {
    ConfigCategory {
        name: I18n.tr(I18n.resolveLanguage("auto", Qt.locale().name), "config.general")
        icon: "configure-symbolic"
        source: "ConfigGeneral.qml"
    }
}
