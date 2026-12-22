# 03 - Xtime Scheduling (Cox Automotive) Reverse-Engineering Notes

Sources used: this session's already-downloaded captures (`capture/runtime-calls.json`, `url-assignations.txt`, `proxy-urls.txt`, `routeMap.json.txt`, `store-names.txt`, `index.html`, `all-classes.js`, `react-bundle.js`) plus the session ground truth. No browser opened.

## 1. Auth / session model

- **Portal entry**: dealer picks the Scheduling portal on `https://x5.xtime.app.coxautoinc.com/panama/` (DealerSelector) -> `preDeeplink.do?&w={webKey}&pt=` -> SPA at `/panama/extjs/scheduling/index.html?webKey=xtm...`.
- **Identity**: Cox single sign-on. Captured `/panama/rest/app/config` returns `loginUrl:"https://login.xtime.app.coxautoinc.com"`, `bridgeSsoEnabled:true`, `coxBridgeSolutionGroupCode:"xti"`, `bridgeLogoutUrl:"https://login.dealertrack.com/logout/"`. Ground truth also lists `xtime.signin.coxautoinc.com` (signin form) and `user-settings.coxautoinc.com` (My Settings).
- **Session artefact**: an httpOnly session cookie set after OAuth at `login.xtime.app.coxautoinc.com`. Every captured request carried **no `Authorization` header and no XSRF token** - `Accept: application/json` on GETs, default ExtJS form encoding on POSTs.
- **Where the session is implied**: explicit `userId=131000920309` query param on read calls (`customer/search`, `ledger/appointments`, `detailsByConfKey`, `releasenotes/product/Schedule`), `userId` in `appointment/create`, plus `tokenId=8008841787` on `settingsDP` and `ledger/appointments`. `webKey` is in the path (lowercase).
- **Logout**: `DP.Config.XT_LOGOUT_URL` (populated at runtime from localization key `dp.login.app.logout.url`, default `/panama/business/preBusinessLogout.do`), then Cox signin. There is also a static `/panama/rest/security/logout` and `getLaunchUrl` portal-hop call.
- **Session expiry is code-driven, not 401-driven**: `finishRequest` decodes every JSON response, reads `errorCode`, and calls `handleAuthenticationFailure(errorCode)`: `ERR0068` -> `document.location.href = DP.Config.XT_SESSION_TIME_OUT_URL`; `ERR0066` -> `DP.Config.XT_LOGOUT_URL`. Auth errors therefore arrive as HTTP 200 JSON with an `errorCode`.
- **Config injection seam**: `DP.Config.initConfigProperties(app_xws_url, app_panama_location_url, app_logout_url, app_sessiontimeout_url, app_support_url, app_outbound__v2_url)` is called with localized strings (`DP.Instance.localization`), i.e. the logout/timeout/support URLs come from `GET /panama/rest/dealers/{webKey}/data?localizationPattern=dp,common.dealer_selector,common.footer,common.header,common.customer,xtmsgr.autotext,business.nav1,business.customer,terms.inactive` (captured, status null).
- **webKey**: `xtm20260814115234xx1` - `xtm` + 14-digit timestamp (2026-08-14 11:52:34) + 3-char suffix. Use lowercase in `/panama/rest` paths; `oe/rest` and `quote/history` want uppercase (`XTM...`).

## 2. DP.Config table (from `Ext.define("DP.Config",{singleton:true,...})` in all-classes.js)

| Key | Value in bundle | Note |
|---|---|---|
| `IS_DEV_ENV` | `false` | |
| `ALLOW_WORKBOOK_EXPANSION` | `false` | ledger workbook expansion off |
| `LOCALIZED_STRINGS_ATTRIBUTE` | `"strings"` | localization attribute name |
| `XWS_URL` | `"/panama/rest"` | also reassigned in `initConfigProperties` |
| `XT_URL` | `"/panama/rest"` | same host/path |
| `OUTBOUND_URL` | `"/panama/rest"` | same host/path |
| `XT_LOGOUT_URL` | `""` (runtime) | set from `app_logout_url` |
| `XT_SESSION_TIME_OUT_URL` | `""` (runtime) | set from `app_sessiontimeout_url` |
| `XT_UI_URL` | runtime (`k` arg) | set in `initConfigProperties` |
| `SUPPORT_URL` | `""` (runtime) | default `http://xtime.zendesk.com/anonymous_requests/new` |
| `CONTACT_US_URL` | `"http://xtime.com/about/contact-us/"` | |
| `XPRICING_UI_URL` | `"/xpricing"` | |
| `CONFIG_XWS_URL` | `"/panama/config/data"` | e.g. `/panama/config/data/language.json` |
| `IMAGE_URL` | `"/oe/getVehicleImage?"` | used against `xmmext-prod.xtimeapps.xtime.com` |
| `REPORTS_URL` | `"/nodejsprint"` | |
| `STATIC_HOSTING_URL` | `"/panama/xtui"` | e.g. `/panama/xtui/MANIFEST.MF` |

## 3. Version footprint

| Signal | Value | Where |
|---|---|---|
| `<meta name="version">` | `8.47.1-hf.4` | `index.html` |
| Footer build string | `v8.47.2-SNAPSHOT - 2837` | session ground truth |
| Asset build stamp | `20261210-0842251271` on `all-classes-<stamp>.js` and `DP-all{,_2.._5}-<stamp>.css` | `index.html` |
| React asset hashes | `index-deSNH5KJ.js`, `index-e8qh3QuC.css` | `index.html` |
| Panama REST service version | `7.78.34` (`/app/config` -> `data.version`) | captured call 53 |
| SVP / store flags | `storeId:"10687"`, `serviceProEnabled:true`, `interactiveMPIEnabled:true`, `interactiveMPISignatureEnabled:true`, `detailedEstimate:false`, `flexpayEnabled:false` (`/v1/svpInfo`) | captured call 52 |
| Version resolver | `XT.util.VersionNumber.getBuildNumber()` reads `buildNumber.txt` and regexes `(xtui-\d*\.\d*\.*\d*\.*\d*-*\d*)$` / `bom_build_number` | all-classes.js |
| Build probes | `GET /panama/rest/commonxt/buildVersion` (also `/panama/xtui/MANIFEST.MF`) | static + captured (status null) |

Capture window: the `_dc` timestamps span `1797874097248` .. `1797875576177` ms = 2026-12-21 17:28:17Z .. 17:52:56Z (11:28-11:53 America/Chicago).

## 4. Bundle inventory

| File | Bytes | Notes |
|---|---|---|
| `index.html` | 5,029 | shell; meta version, CSS/JS stamps, GTM x2 (GTM-53GBJD4, GTM-TFH4W6D), Pendo agent `7ae9f891-88aa-4b12-434c-6c5a7a8b7896`, Typekit `rcs6chq`, Google Fonts, swfobject, babel-polyfill 7.8.3, react module + css |
| `all-classes.js` (`all-classes-20261210-0842251271.js`) | 4,318,309 | ExtJS app bundle; 1,180 `Ext.define(...)` declarations |
| `react-bundle.js` (`resources/app/dist/assets/index-deSNH5KJ.js`) | 11,390,626 | React sub-app + vendor libs (`@mui/`, `axios`, `redux`, `lodash`, `date-fns`, `yup`, `pdfjs` (63 refs), `react-dom`) |
| `DP-all*.css` x5 | (not measured) | same build stamp |

### Class census of `all-classes.js` (1,180 `Ext.define`)

| Namespace | Count | Breakdown of interest |
|---|---|---|
| `DP.*` | 603 | `DP.view.*` 282, `DP.model.*` 113, `DP.controller.*` 87, `DP.store.*` 54, `DP.util.*` 32, `DP.services.*` 14 |
| `Ext.*` | 435 | ExtJS framework (Ext.data 64, Ext.grid 45, Ext.chart 32, Ext.layout 36, Ext.dom 18, Ext.form 27, ...) |
| `XT.*` | 113 | shared Cox Xtime chrome: `XT.common.header.*` (Main/Top/Bottom/Motd/XtUserProfile/InboundCallLog/Menu/SimpleButton/XtModal/XtPopup), `XT.common.sso.view.*` (BridgeBar, BridgeIDPopup, ActionBar), `XT.common.dealerselector.*`, `XT.util.*` 16, `XT.model.*` 17 |
| `OV.*` | 14 | overrides |
| `ExtThemeNeptune` | 13 | theme |
| `helpModel`, `Customer` | 1 each | misc |

`store-names.txt` holds 167 unique `Ext.define` names, and 167 = `DP.model.*` (113) + `DP.store.*` (54) exactly, so that file is the DP model+store census. Store examples: `DP.store.LedgerAppointments`, `DP.store.TimeSlots`, `DP.store.CarryOverAppointments`, `DP.store.MaintenanceServices`, `DP.store.Transportations`, `DP.store.Vehicles`, `DP.store.Advisors`, `DP.store.Teams`, `DP.store.Customers`, `DP.store.Promotions`, `DP.store.ReservationList`.

### React sub-app surface

`react-bundle.js` ends its UMD-style export by assigning `window.xtimeReactScheduling = {...}`; ExtJS consumes those through `{xtype:"react-component", render: React.createElement(...)}`. Exported members (every one found in all-classes.js as `xtimeReactScheduling.<Name>`):
`MsgCount`, `MsgCenter`, `ManagerOverride`, `OEMCustomerSearchComponent`, `AuditLogComponent`, `NewReportsLauncher`, `InboundCallLogging`, `RideShareDrawerComponent`, `LuxeValetComponent`, `ClutchLoaner`, `UIComponents`, `__InterstateThemeProvider`, `__interstateThemeRegistry`.

So the ~11.3 MB react bundle is not the SPA - it is the chat/messaging centre (`MsgCenter`/`MsgCount`), manager-override modal (`ManagerOverride`), OEM customer search, audit log, reports launcher, inbound call logging, rideshare drawer, Luxe valet and Clutch loaner embeds. It fetches with its own wrapper: `baseUrls.current = {app: window.location.origin, api: "/panama/rest"}`, `fetch(..., headers:{"Content-Type":"application/json"})` - independent of the ExtJS `Accept: application/json` + form-encoded convention.

The one React-authored endpoint found: `POST /panama/rest/user/checkUserAndPermissions` with `application/x-www-form-urlencoded` body `overrideCode=<code>&webKey=<webKey>`, returns `{success, ...}` (throws `message` on failure).

## 5. Quirks

1. **The hash never moves.** `initHistory()` does `Ext.util.History.init(...)` then `Ext.History.add("Dp")` and registers `historyHandler`, which itself calls `Ext.History.add("DP")`; `doBackOrF5()` re-routes to `dashboard` after the dirty check. Result: the address bar stays `...?webKey=...#DP` on every screen, the visible route lives only in the ExtJS `routeMap` state. Consequences: a hard reload always lands on the dashboard (or the dirty prompt), and deep links only work via the login controller's `from:{login:{routeFn:"..."}}` callbacks (deepLinkToCustomerSearch, deepLinkToMakeAppointmentForm, deepLinkSearchCustomers, deepLinkShowTimelineScreen, onCustomer360FromLogin).
2. **Capacity override dialog on booking.** `timeslot/availability` answers `success:true` while carrying `nonAvailReasons` (`ERR0034` day capacity, `ERR0050` insufficient capacity same day). Slot rows expose `isOverridable()`; picking one fires `overridetimeslotselect`, the confirmation copy is `dp.appointment.override_popup_confirmation` ("Do you want to proceed with override?") / `dp.appointment.constraints_need_override_message` ("In order to proceed you need to override the following constraints:"), and the created appointment is posted with `isOverrideTimeSlot=true` (present in the captured create body). Related error dictionary entries: `ERR1005` "Current time slot doesn't have available loaner capacity", `dp.errors.time_slot_capacity_violation` "Current selected time slot doesn't have enough capacity", `dp.errors.greeter_capacity_doesnt_exist_selected_time`.
3. **Manager override split across two runtimes.** ExtJS owns the 6-digit numeric `OVERRIDE_CODE_DIGIT_LENGHT:6` in `XT.common.header.XtUserProfile` ("Code must be six numbers"), while the React `ManagerOverride` modal validates `minLength:8, maxLength:9` on a `type:"password"` input, then POSTs `overrideCode` + `webKey` to `/panama/rest/user/checkUserAndPermissions`. The modal strings are `dp.managerOverride.manager_override_needed` ("Manager override is needed to proceed with the selection."), `override_code_location` ("Your override code is located in your profile."), default error `dp.appointment.not_have_override_permission`. A migration banner says the approval mechanism changed Oct 30 to override codes. Dealer flags: `settingsDP.settings.greeterCapOverrideEnabled:true`, `newManagerOverrideEnabled:true`.
4. **Session expiry via `errorCode`, not HTTP status.** `ERR0068` -> `XT_SESSION_TIME_OUT_URL`; `ERR0066` -> `XT_LOGOUT_URL`. There are **100 distinct `ERR###` codes** in `all-classes.js` (ERR0001..ERR1023) and exactly one (`ERR0023`) in the react bundle.
5. **36 of 94 captured calls have `status:null` / no response body** - in-flight, cancelled-by-navigation, or masked duplicates. Duplicate bursts are the norm: `trims` 5x, `recommended` 5x, `timeslot/availability` 4x, `advisors/availability` 3x, `operatingTimeslots` 3x, `transportOptions` 3x, `upcomingAppointments` 6x.
6. **`appointment/create` oddity**: `totalSvcTimeInMins=20` but `promisedDateTime=2026-12-22 17:00:00` for a 14:00 start (`apptDateTime` echoed back as `2026-12-22 14:00:00`); `timeElapsed=992` (seconds on the form); `rcOverriddenById=93014135121` while the operator `userId=131000920309`; `isOverrideTimeSlot=true`.
7. **`_dc` cache-buster** is a ms epoch and the **`webKey` embeds an old timestamp** (`xtm20260814115234xx1` -> 2026-08-14) that does not match the 2026-12-21 visit - so do not derive "today" from webKey.
8. **Casing rules differ**: `/panama/rest/dealerxt/{webKey}/...` lower; `DP.GlobalProperties.webkey.toUpperCase()` used for `quote/history`; `oe/rest` dealerCode is uppercase `XTM...`.
9. **Literal typos and trailing spaces in bundle paths** (copy verbatim): `appointment/partsShippngInfo/vin/{}`, `dealerxt/repairOrder/{}/details/` (trailing slash), `dealers/{}/companyProperty/` (trailing slash), `dealerxt/{}/customer/{}/sendOutBoundSMS ` (trailing space in the literal), `dealerxt/{}/customer/optOutCustomerForSMSMarketing/{}/DEALER_PORTAL`, `dealerxt/commonconsumer/{}/auditlog/xti-consumer-360/url`, `dealerxt/luxe/availability`, `partner/dealer/{}/kengarff/make/{}/vin/{}`.
10. **Two API generations in one UI**: `isDP7Request=true` on `services/vehicle/{vin}/recommended`, `/v1/svpInfo`, plus a separate `app_outbound__v2_url` localization key and `DP.Config.OUTBOUND_URL`.
11. **Dealer settings payload leaks integration config**: `settingsDP.settings` ships `googlePlacesAPIKey` and `googlePlacesLuxeValetAPIKey` values, `companies[]` list (BUICKUSA, CADILLACUSA, CHEVROLETUSA, DEALERTIRE, FLAI_SCHEDULING_API, GM-3SYNERGY, GM-DTAP, GMCUSA, GMUSA, SCI, SERVICEPRO, TOYOTA, TOYOTAUSA, XTIME), `operatingHours[]`, `locales[]`, chat/checkin/rewards switches.
12. **`TRUNCATED` capture cap** of 4000 chars affects the six largest responses (settingsDP tail, dealers/{wk}/data localization strings, trims, country/district list, ledger appointments).

## 6. Replay recipe (minimal, based only on captured calls)

Transport rules: cookie-authenticated `fetch`; header `Accept: application/json`; `GET`s carry `_dc=<ms>`; commands are `POST` + `Content-Type: application/x-www-form-urlencoded` (ExtJS default) unless stated; the one JSON POST is `appointment/timeslot/availability`. Never send Authorization/XSRF. Base = `https://x5.xtime.app.coxautoinc.com/panama/rest`.

1. **Bootstrap (read-only, proves the session is alive)**
   - `GET /app/config?_dc=...` -> `{success:true, data:{loginUrl, bridgeLogoutUrl, bridgeSsoEnabled, coxBridgeSolutionGroupCode:"xti", version:"7.78.34", externalOEHost, internalOEHost, serviceQuotingPortalUrl, rideshareHostPattern, ...}}`. If this returns `errorCode` instead of `success`, you are logged out (ERR0066/ERR0068).
   - `GET /dealers/{webKey}/settingsDP?tokenId=...&variant=&countryCode=US&languageCode=en` (truncated at 4000 in capture; `settings.*`).
   - `GET /v1/svpInfo`, `GET /user/scopedDealers?page=1&start=0&limit=25`, `GET /cmpny/scopedCompaniesForUser?page=1&start=0&limit=25`, `GET /dealerxt/system/getSupportedCountryDistricts?page=1&start=0&limit=25`, `GET /dealers/{webKey}/supportedMakes`, `GET /dealers/{webKey}/companyProperty/?p=TELEMATICS`, `GET /dealerxt/{webKey}/attribute/details`, `GET /dealerxt/{webKey}/messageOfTheDay?locale=en_US`, `GET /commonxt/{webKey}/favoritelinks`, `GET /dealerxt/{webKey}/inboundCallLists?locale=en_US`, `GET /releasenotes/product/Schedule?userId=...&locale=en_US&webKey=...`.
2. **Find the customer** - `GET /dealerxt/{webKey}/customer/search?_dc=...&limit=500&searchText=Happe&searchType=1&includeInactiveVehicles=false&includeInactiveCustomers=false&locale=en_US&userId=...&page=1&start=0` -> `customers[].personId`, `customers[].vehicles[].vehicleId/vin/metaVehicleId`.
   - hydrate: `GET /dealerxt/{webKey}/customer/{personId}/getCustomer?_dc=...&id=` (full record incl. `contactInfo`, `customerPrivacy`, `preferredAdvisorId`, `orgUnitId`, `isMobileVerified`)
   - `GET /dealerxt/{webKey}/customer/{personId}/upcomingAppointments?_dc=...&vehicleId={vehicleId}`
   - `GET /dealerxt/{webKey}/customer/{personId}/logs/priorityNotes?_dc=...&page=1&start=0&limit=25`
   - `GET /dealerxt/{webKey}/customer/getVehicleMileage?_dc=...&vehicleId=...&customerId=...` -> `{value:"45447"}`
   - `GET /dealerxt/{webKey}/customer/getCustomerMktSMSOptInPref/{personId}` -> `{data:{MARKETING:"NA"}}`
3. **Vehicle decode/normalize** - `GET /vehicles/make/{make}/variant/{variant}/model/{model}/year/{year}/trims?webKey=...&locale=en_US` (variant came from `vehicles/vin/{vin}/decode`, static-only; the captured chain used `variant=TOYOTAUSA_ENH2`); `GET /vehicles/dealer/{webKey}/vehicleId/{vehicleId}/registrationDate?vin=...`; `GET /vehicles/makes?webKey=...`; `GET /vehicle/webKey/{webKey}/make/{make}/year/{year}/models`; `POST /vehicles/allMake/{make}/years` (form: `scheduledOnly, webKey, page, start, limit`).
4. **Services** - `GET /services/vehicle/{vin}/recommended?_dc=...&make=...&day=2026/12/21&variant=...&webkey={webKey}&isDP7Request=true&willRetry=true&locale=en_US&vehicleId=...&personId=...` (retry semantics: second variant `willRetry=false`; a `willRetry=true` replay returned `{success:false,statusCode:1,message:"An error has occurred."}`).
   - `POST /services/dealer/{webKey}/variant/{variant}/make/{make}/model/{model}/year/{year}/servicepoints/mileagesNew` (form: `drivingCondition=Normal&locale=en_US&variant&trim&engineType&engineSize&driveType&transmissionType&vin&regDate=2023-01-01&metaVehicleId`) -> `menuSelections:[{MILEAGE:5000.0}, ... up to 120000]`.
   - `POST /services/dealer/{webKey}/make/{make}/model/{model}/year/{year}/unscheduledservices/kind/all?_dc=...` (form: `variant, locale, drivingCondition, mileage, consumerBookableOnly, metaVehicleId, trim, engineType, engineSize, driveType, transmission, page, start, limit`).
5. **Pick advisor + slot**
   - `GET /dealerxt/{webKey}/appointment/new/info?appointmentDate=2026-12-21` -> `{success:true, canUserAdjustDuration:true}`
   - `GET /dealerxt/{webKey}/transportOptions?customerId=&vehicleId=&page=1&start=0&limit=25` (edit adds `reservationId`) -> `transportationTypes[]` ids 0/1/2/3/5 with `attributes` and `policies[{displayString, canOverride}]`.
   - `POST /dealerxt/{webKey}/appointment/advisors/availability` (form: `locale, totalTimeInMins, transportationType, customerId, vehicleId, maintenanceSvcIds, isExtendedHrAppt`) -> `selectedAdvisorId`, `teamGreeterMap[teamId][{participantId,name,available}]`.
   - `GET /dealerxt/{webKey}/operatingTimeslots?selectedDate=2026-12-22` -> `timeSlots[]` 15-min grid, `date`.
   - `POST /dealerxt/{webKey}/appointment/timeslot/availability` (JSON: see 02 §2.2) -> `nonAvailReasons[]`/`success`.
   - `POST /dealerxt/{webKey}/appointment/timeslots?_dc=...` (form: `locale, selectedDate, totalTimeInMins, teamId, appointmentId, customerId, vehicleId, isSelectedAdvOverriden, page, start, limit`).
6. **Book** - `POST /dealerxt/{webKey}/appointment/create` (form; exact fields in 02 §2.1) -> `{"apptDateTime":"2026-12-22 14:00:00","confKey":"X05JKP3VF0","infoCodes":[],"reservationId":69445914235,"success":true}`.
7. **Confirm / verify** - `GET /dealerxt/{webKey}/customer/{personId}/upcomingAppointments?excludeApptId=69445857772&vehicleId={vehicleId}` now contains the new `confirmationKey:"X05JKP3VF0"`, `reservationId:69445914235`, `advisorId:50006048660`, `teamId:90000050466`, `placedMethod:"PHONE"`, `createdById:93014135121`; `GET /dealerxt/{webKey}/appointment/{confKey}/detailsByConfKey?locale=en_US&userId=...`; `GET /user/{userId}/dealer/{webKey}/bookingStats?appointmentId=&selectedDate=2026-12-22&userId=...&webKey=...`.
8. **Ledger read-back** - `GET /ledger/appointments?startDate=2026-12-21&endDate=2026-12-22&tokenId=8008841787&locale=en_US&includeCancelledAppts=true&userId=...&page=1&start=0&limit=25` -> `{success, xmarkCode:"200", appointments:[{reservationId, confirmationKey, startTime, attendanceStatus, lifecycleState, transportationOption, advisorName, isCarryover, dmsIntegrationError, notifications[] ...}]}`; `GET /ledger/carryover/list?currentDealerDate=2026-12-21&reconFlow=true&page=1&start=0&limit=25` -> `carryOverAppointments:[]`.
9. **Modify path** - `GET /dealerxt/{webKey}/appointment/{confKey}/detailsByConfKey` -> `appointmentDetail` (customer, vehicle, advisorName, alternateRoId, integStatusCode/Desc, promisedEndDate, reservationType) + capability flags `canUserAdjustDuration, canUserCancelAppointment, canUserEditAppointment, canUserModifyApptStatus, canUserModifyDMSAppointment, canUserRemoveRO`; then `appointment/timeslots` with `appointmentId`, `advisors/availability` with `appointmentId` + `selectedDateAndTime`.

## 6.1 Second pass (Dec 22, 2026) - what was closed

- Routes confirmed live: twt_dashboard (Message Center via header .messages-count), addnotes (Add Note form), editcustomer (Edit Customer form). Route coverage is now 18 observed / 12 static.
- Appointment writes captured: POST appointment/{reservationId}/update (same payload family as create + isReplaceDmsAppointment; returns confKey/reservationId/apptDateTime), POST appointment/{reservationId}/updateReservationStatus (form: userId, locale, status=CANCELLED, cancelReason, emailConfirmationReqd; returns {"success":true,"message":"The appointment was cancelled successfully"}).
- Reads captured: appointment/{reservationId}/details (appointmentDetail incl. maintenanceServices[{id, price, dmsOpcode, definitionId, shopDurationMins}]), transportOptions (transportationTypes[{id:0 Drop off vehicle},{id:1 Wait, waiterMaxDurMins:999},{id:2 Request a loaner,...}]), payment/details ({success:true}).
- Customer writes captured: POST customer/{userId}/updateCustomer (JSON; path carries the logged-in userId 131000920309, body carries personId), POST customer/log/add (customerId, notes, eventType=21 GENERAL - dropdown options GENERAL/INTERNAL/CUSTOMER/SERVICE/PRIORITY NOTE), POST customer/logs (fromDate/toDate/customerId/eventType/page), GET customer/logs/text/{customerId} (activityLogResults incl. SMS_SEND entries).
- TWT/chat host discovered: chatgateway.xtime.com with uppercase dealerCode - /chatgateway/rest/data/dealer/{dealerCode}/info, /chatgateway/rest/data/history?uri=/chat/history/countByCustomer?dealerCode=, /chatgateway/rest/roster/users?dealerCode=, /chatgateway/rest/data/dealer/{dealerCode}/get_ooo_users, POST /chatgateway/rest/data/history?uri=/chat/history/pages?dealerCode= with body {"context":{"CUST_ID":...,"DEALER_CODE":"XTM..."},"days":5,"includeNotification":true,"chatType":"customerChat"} (CORS preflight OPTIONS observed). Boot also hits login.xtime.app.coxautoinc.com/rest/login/chatEnablement?dealerCode=...&useShard=false.
- Header SCHEDULING nav menu observed to open with items CONFIGURE / REPORTS / CATALOGS / INSPECT (other portals).

## 7. Open gaps


- **No response shapes for 36/94 calls** (`status:null`): appointment/timeslots, appointment/timeslots variant, bookingStats, 4 of 5 operatingTimeslots, 3 of 5 recommended, most trims/models/years calls, attribute/getAttributes, getGmRewardsInfo, user/infoNew, dealers/{wk}/data, buildVersion, vehicle/webKey.../models, dealership data.
- **Never captured (static-only)**: everything in 02 §3 (appointment update / updateReservationStatus / customer log add / updateCustomer / TWT chatgateway endpoints are now observed - see 6.1). Notably appointment `notes/update` / `clearRO` / `updatePromiseTime` / `visitInfo`, carryover save + skills, `capacityUsage`, `roHistory` + `ROHistoryTotal`, `decode` VIN, SMS send (`sendOutBoundSMS `, `sendSMSMarketingInvitation`, `optOutCustomerForSMSMarketing`), `twt/chat/unreadCounts/10`, `ledger/monthViewData`, `ledger/appointments/grouped`, `appointments/unreadSMSCount`, `manualNotification`, `reports/biurl`, `releasenotes` ack, `s3/signedurl`, `saveContract`, `payment/*`, `quote/*`, `prero/*`, `partner/*`, `outbound/*` (all callList/performance/bdc/callList details), `user/dealer/{wk}/details(/update)`, `checkUserAndPermissions` (manager override), `dealerxt/{wk}/contact`, `getDealerAttributes`, `property/getDealerAttributes`, `getDeepLinkUrl`, `asrestimate/quoteStatus` response beyond `{success:true}`.
- **Auth handshake not observed**: how the httpOnly cookie is minted (OAuth authorize/token hops at `login.xtime.app.coxautoinc.com`, the `bridgebar` sessionId call, the `xtime.signin.coxautoinc.com` form, `user-settings.coxautoinc.com`). Cookie name/flags/ttl unknown.
- **Hash token per screen** unknown: `#DP` is constant by construction; the only per-screen key is the in-memory route name and `pageId` (`/d7/scheduler/*`). What `pageId` is used for (metrics/analytics) is not evidenced.
- **`tokenId=8008841787`** semantics unknown (session token id? portal token?). `userId` vs `rcOverriddenById` vs `createdById` provenance is partly unclear.
- **Manager override final step**: it is unknown whether the override code is echoed again into `appointment/create` (the create body had `isOverrideTimeSlot=true` but no override code) or whether `checkUserAndPermissions` flips a server-side session flag.
- **Cox bridge bar content** (vAuto / Xtime / "Attach more solutions" app switcher markup, notification center inside bridge) is an externally loaded script (`bridgeBarUrl`, empty string for this dealer) - no bundle evidence, only session ground truth.
- **Truncated payload tails** at 4000 chars: `settingsDP` (past `operatingHours`), `dealers/{wk}/data` localization strings, `trims` nested vehicleInfo, `getSupportedCountryDistricts` (textProviders), `ledger/appointments` (appointments beyond the first).
- **`willRetry=true` recommended-services failure** (`{"declinedServicesEnabled":false,"message":"An error has occurred.","statusCode":1,"success":false}`) is unexplained; suggests retry/backoff semantics on the recommended call.
- **Legacy `OE` endpoints** (`/oe/rest/...`, `oe/rest/services/printreporturl/2`, `/oe/rest/environment/uiconfig`, `/oe/getVehicleImage`) have no captured responses (image calls all status null).
- **Error dictionary coverage**: 100 `ERR####` codes exist in the bundle; only `ERR0034`, `ERR0050` (observed), plus `ERR1000-1007` and a few capacity messages were mapped here.
- **Consumer side** (`consumer.xtime.com/scheduling?...selfcheckin=true`, `dealership.selfcheckin.com`) content, `selfCheckInLink` generation, and any shared state between dealer booking and consumer self-check-in are not evidenced beyond the anchor template.
- **CSRF posture**: react axios carries default `xsrfCookieName:"XSRF-TOKEN"`/`xsrfHeaderName:"X-XSRF-TOKEN"` library defaults, but no cookie or header was seen; whether POSTs actually require any token is untested.

## 8. Counts

- Routes: 30 in routeMap, 18 observed / 12 static; 9 pageIds.
- Endpoints: first pass 94 calls -> 47 templates; second pass added 15 templates (appointment update/cancel/details, transportOptions, payment/details, customer log add/logs/text, updateCustomer, chatgateway set) -> 62 observed templates; 104 static-only candidates; 29 static confirmations.
- Classes: 1,180 `Ext.define` (DP 603: 282 view, 113 model, 87 controller, 54 store, 32 util, 14 service); store-names.txt = 167 DP model+store.
- Bundles: all-classes.js 4,318,309 B; react-bundle.js 11,390,626 B; index.html 5,029 B.


## 9. Third pass (router-driven, Dec 22 2026)

- Calling `DP.controller.Router.routeTo(route)()` from the page console switches screens without touching the URL hash (stays #DP). Some views throw `Cannot read properties of null (reading 'addCls')` after their data calls; the calls still fire.
- Routes now confirmed live: release_notes (Update History, GET releasenotes/product/Schedule/all -> {"data":[],...}), callList, agentCallList, performance, bdcMgmt - all via UPPERCASE dealerCode outbound endpoints (see 02 section 7).
- Routes still storage-only (need extra state or are unreachable in this dealer config): ro, callListDetails, convertlead, addvehicle, login, logout.
- tenant oddity observed: one outbound call (assignedAgents) returned HTTP 500 HTML.

## 10. Fourth pass (Dec 22, 2026) - remaining routes + direct probes

- `ro` route: loads Service RO CSR app in iframe `https://servicero.xtime.app.coxautoinc.com/dashboard?webKey=...&appEnv=`; its API host is `csrapi.prod.xtimeapps.xtime.com` (rest/config/ui?appEnv=prod&appSource=IND&appType=CSR, rest/user/userdetails/{username}, rest/config/app, rest/user/scopeddealers/{userId}, rest/log/writeLogEntry) and `login.xtime.app.coxautoinc.com/rest/login/jwt/xsession` (POST). This dealer shows "Application cannot be launched. Please check user permissions and launch parameters" (no CSR permission). Dealer portal `portalInfo` returns `configureEnabled:true, outbound7Enabled:false, st7Enabled:true, st7DashboardEnabled:true, dp7LauncherEnabled:true, mk7Enabled:false, xPricingEnabled:false`.
- `addvehicle` route: Add Vehicle form (Add Manually + VIN Decode); VIN decode -> GET `vehicles/vin/{vin}/decode`; save -> POST `/panama/rest/customer/vehicle/add` form: licenseNumber, year, make, model, color, vin, mileage, stockNumber, mileageDate, primaryVehicle, avgMileage, trim, engineType, engineSize, driveType, transmissionType, isDefault, isBizPortal, customerId, webkey, tokenId. Returns nothing but immediately the new vehicleId is queried for registrationDate.
- `logout`: profile menu Sign out -> GET `/panama/rest/security/logoutLocal` (+ `/panama/rest/mstr/logoutLocal`) -> `https://signin.coxautoinc.com/logout?bridge_solution=xti` -> `https://login.xtime.com/` -> `https://xtime.signin.coxautoinc.com/authorize/?state=...&client_id=c67e26021be74eb2b446075da89e1bc1&redirect_uri=https://authorize.coxautoinc.com/oauth2/v1/authorize/callback&response_type=code&display=page&scope=openid`.
- `login` route: OAuth code flow at login.xtime.app.coxautoinc.com/oauth/?code=...&state=..., sign-in at xtime.signin.coxautoinc.com, then dealer selector, then SPA.
- Direct authenticated probes (`fetch` inside the page) filled most static-only GET/read endpoints - full table in 02 §8. Notable finds: `user/dealer/{webKey}/details` returns the user's `overrideCode` (6-7 char; `HEY353799` for this user), `userType:COREDOMAIN`, `isInspectUser:true`; `ledger/monthViewData` POST DTO = {dateStr, dimensions (typo alias dimmenssions), date, reconFlow} and returns month aggregates; `checkUserAndPermissions` is form overrideCode+webKey (bad code -> ERR0077); `notes/update` form {notes}; `updatePromiseTime` form {promiseDateTime}; `clearRO` POST no body returns capability flags; `dealerxt/sms/number` needs ?webKey (ERR01001 without).
- Routes now 28/30 driven; only `callListDetails` and `convertlead` remain static-only (need an outbound call-list record; this dealer's call list is empty).
- Side effect this pass: POST customer/vehicle/add created a second vehicle record (vehicleId 99134671544, same VIN 2T3P1RFV6PC335838) under Bethany Happe (personId 58093402870). Probes also updated a cancelled appointment's note/promise time (RID 69445914235).
- Session ended with logout; the session cookie is invalidated.

## 11. Fifth pass (Dec 22, 2026) - completion

- Routes: all **30 of 30** are now confirmed live. `callListDetails` was driven by calling `DP.controller.outbound.callList.CallListDetails.initCallListDetails(record, store, mode, entity)` directly (synthetic store/record): it fetches `getDealerMarketingSMSConfig` then `outbound/dealerCode/{DEALER}/tasks/taskStatus` + `tasks/workStatus`. `convertlead` was driven by calling the route with an appointment record: it is the lead-appointment variant of the appointment form (same load chain plus appointmentId in timeslots/availability bodies; screen "Convert a lead - Existing Appointment CONF# ...").
- Manager override success path captured: `user/checkUserAndPermissions` with the user's `overrideCode` returns `success:true, userId:93014135121, overrideAdvisor:true, overrideLoaner*, overrideWaiter*, overrideValetCustomerEligibility:true, overrideTimeslot:true, changeScheduledGreeter:true` (userId 93014135121 = rcOverriddenById used in appointment create). Bad code = ERR0077.
- Chat transport: XMPP via Strophe (BOSH `/http-bind` or WebSocket `wss://<chat host>:443/ws`); server URLs from dealer chat config fields `chatServerBoshUrl` / `chatServerWsUrl`. Full chatgateway.xtime.com path list and the login-service JWT endpoint family (jwt/xsession, jwt/refresh, jwt/logout, jwt/xtaccess/webkey/{webKey}, isbrowserlogin, minversion, longtoken/jwt, mobileauth/token, secured/dealerselector/mydealers) are enumerated from the react bundle in 02 §9.
- Remaining unknowns are only the write paths deliberately not fired (SMS sends, opt-out, carryover writes, outbound/dialer writes, FSA appointment create, GM rewards soft-register, saveContract, manualNotification, outbound sendEmail/updateAudience/reassign/closeTask) plus the consumer-facing consumer.xtime.com pages and the externally hosted Cox bridge-bar script.
