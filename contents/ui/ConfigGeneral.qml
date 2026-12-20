import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kcmutils as KCM
import org.kde.kirigami as Kirigami

import "i18n.js" as I18n

KCM.SimpleKCM {
    id: page

    property alias cfg_language: languageBox.currentValue
    property alias cfg_refreshInterval: refreshSpin.value
    property alias cfg_daysAhead: daysSpin.value
    property alias cfg_showOverdue: overdueCheck.checked
    property alias cfg_maxPerGroup: maxSpin.value

    readonly property string pageLanguage: I18n.resolveLanguage(String(cfg_language || "auto"), Qt.locale().name)

    function t(key, args) {
        return I18n.tr(pageLanguage, key, args || []);
    }

    Kirigami.FormLayout {
        anchors.left: parent.left
        anchors.right: parent.right

        QQC2.ComboBox {
            id: languageBox

            Kirigami.FormData.label: page.t("config.language")
            textRole: "text"
            valueRole: "value"

            model: ListModel {
                id: languageModel

                ListElement { value: "auto"; text: "" }
                ListElement { value: "en"; text: "English" }
                ListElement { value: "tr"; text: "Türkçe" }
            }

            function refreshLabels() {
                languageModel.setProperty(0, "text", page.t("config.languageAuto"));
            }

            Component.onCompleted: refreshLabels()

            Connections {
                target: page
                function onPageLanguageChanged() {
                    languageBox.refreshLabels();
                }
            }
        }

        QQC2.SpinBox {
            id: refreshSpin
            Kirigami.FormData.label: page.t("config.refreshInterval")
            from: 30
            to: 3600
            stepSize: 30
            editable: true
        }

        QQC2.SpinBox {
            id: daysSpin
            Kirigami.FormData.label: page.t("config.daysAhead")
            from: 1
            to: 13
            editable: true
        }

        QQC2.SpinBox {
            id: maxSpin
            Kirigami.FormData.label: page.t("config.maxPerGroup")
            from: 1
            to: 50
            editable: true
        }

        QQC2.CheckBox {
            id: overdueCheck
            Kirigami.FormData.label: page.t("config.overdue")
            text: page.t("config.showOverdue")
        }

        Kirigami.Separator {
            Kirigami.FormData.isSection: true
        }

        QQC2.Label {
            Kirigami.FormData.label: page.t("config.apiToken")
            text: page.t("config.tokenStorage")
            font: Kirigami.Theme.smallFont
            opacity: 0.8
            wrapMode: Text.Wrap
        }
    }
}
