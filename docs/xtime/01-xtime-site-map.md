# 01 - Xtime Scheduling (Dealer App) Site Map

Reverse-engineering notes compiled from material already pulled into this session: `capture/runtime-calls.json` (94 captured HTTP calls), `url-assignations.txt`, `proxy-urls.txt`, `routeMap.json.txt`, `store-names.txt`, plus the already-downloaded `index.html`, `all-classes.js` (4,318,309 bytes) and `react-bundle.js` (11,390,626 bytes). No browser was opened for this pass.

Legend: **[OBSERVED]** = screen was driven live in the captured session (a captured call is attributable to it, see Evidence column). **[STATIC]** = route exists in the SPA route map but no captured traffic can be tied to it.

## 1. Application shell

| Item | Value | Source |
|---|---|---|
| Scheduler SPA | `https://x5.xtime.app.coxautoinc.com/panama/extjs/scheduling/index.html?webKey=xtm...` (hash `#DP`) | session ground truth, `index.html` |
| Document title | `Scheduling` | `index.html` `<title>` |
| `meta name="version"` | `8.47.1-hf.4` | `index.html` head |
| ExtJS single bundle | `all-classes-20261210-0842251271.js` (on disk as `all-classes.js`, 4,318,309 B) | `index.html` `<script>` |
| Stylesheets | `DP-all-20261210-0842251271.css`, `DP-all_2-...css`, `DP-all_3-...css`, `DP-all_4-...css`, `DP-all_5-...css` (same build stamp `20261210-0842251271`) | `index.html` |
| React sub-app | `resources/app/dist/assets/index-deSNH5KJ.js` + `index-e8qh3QuC.css` (`react-bundle.js`, 11,390,626 B) | `index.html` |
| Legacy history form | `<form id="history-form">` with `#x-history-field` / `#x-history-frame` (ExtJS History manager) | `index.html` |
| Third-party tags | Google Tag Manager `GTM-53GBJD4` and `GTM-TFH4W6D`; Pendo agent key `7ae9f891-88aa-4b12-434c-6c5a7a8b7896`; Adobe Typekit `rcs6chq`; Google Fonts (Roboto Flex/Mono/Serif); `resources/swfobject.js`; `resources/libs/babel-polyfill/7.8.3/polyfill.min.js` for IE11 | `index.html` |
| Footer version | `v8.47.2-SNAPSHOT - 2837` (session ground truth; bundle has `XT.util.VersionNumber.getBuildNumber` reading `buildNumber.txt`, plus `MANIFEST.MF` / `buildVersion` endpoints) | session ground truth + bundle |

## 2. SPA hash routes (30 keys in `DP.routeMap`)

Hash prefix mechanics: `initHistory()` calls `Ext.util.History.init(...)` then `Ext.History.add("Dp")`, and on every history `change` event `historyHandler` re-adds `"DP"` (`Ext.History.add("DP")`). That is why the address bar hash stays `#DP` regardless of screen; the visible screen is held in the router state, not in the hash. Back/F5 is handled by `doBackOrF5()` which re-routes to `dashboard` after a dirty-data check.

Every route value is `{controller:"...", pageId:"...", defaultConf:{routeFn:"..."}}`. Controller names below are relative to `DP.controller.`; verified present in `all-classes.js` except two that resolve to a different class name (noted in the table).

| Route (`#DP/...`) | controller | pageId | Purpose | Status | Evidence / captured calls |
|---|---|---|---|---|---|
| `#DP/login` | `Login` | - | Session bootstrap / deep-link landing (Login controller). Inbound deep-link hooks: initDashboard, deepLinkToCustomerSearch, deepLinkToMakeAppointmentForm, deepLinkSearchCustomers, deepLinkShowTimelineScreen, onCustomer360FromLogin, showNavigationForLedger. | [OBSERVED] |Observed: OAuth sign-in chain login.xtime.app.coxautoinc.com (oauth code/state) -> xtime.signin.coxautoinc.com -> dealer selector -> /panama/extjs/scheduling SPA dashboard (deepLink handlers).|
| `#DP/dashboard` | `Navigation` | `/d7/scheduler/dashboard` | Dealer scheduling dashboard (landing after login). Hosts the session bootstrap fan-out (config, dealer settings, ledger snapshot, MOTD, release-notes gate). | [OBSERVED] | Bootstrap fan-out captured immediately after login: /app/config, /v1/svpInfo, /dealers/{wk}/settingsDP, /user/scopedDealers, /cmpny/scopedCompaniesForUser, /dealerxt/{wk}/inboundCallLists, /dealerxt/{wk}/messageOfTheDay, /releasenotes/product/Schedule, /commonxt/{wk}/favoritelinks, /dealers/{wk}/supportedMakes, /dealers/{wk}/companyProperty/?p=TELEMATICS, /dealerxt/{wk}/attribute/details, /dealerxt/system/getSupportedCountryDistricts, /vehicles/makes, /dealerxt/{wk}/asrestimate/quoteStatus, /ledger/appointments, /ledger/carryover/list |
| `#DP/twt_dashboard` | `Navigation` | `/d7/scheduler/twtdashboard` | TWT (two-way texting) dashboard: chat/message centre, unread counters (twt/chat/unreadCounts/10), privacy-verified gate. | [OBSERVED] |Drive: TWT Message Center (two-way texting) opened from header .messages-count icon: filters (Advisor/Team, RO Status, Conversations, Appointments), search "name, phone#, RO#", Actions, New Message, unanswered-messages alert, conversation grid (Name/Advisor/Appt Date/RO Status/Conversations/Time). Loads chatgateway.xtime.com + login...chatEnablement.|
| `#DP/release_notes` | `releasenotes.ReleaseNotes` | `/d7/scheduler/releasenotes` | On-demand release notes page (releasenotes/product/Schedule + releasenotes/ack). | [OBSERVED] |Drive (router-driven via DP.controller.Router.routeTo): Update History screen; GET releasenotes/product/Schedule/all -> {"data":[],"statusCode":0,"success":true}.|
| `#DP/tour` | `Navigation` | - | Product tour / onboarding overlay (Navigation.onTour), hideOnDestroy. | [OBSERVED] |Drive: Tour overlay with Back/Next steps (Navigation.onTour).|
| `#DP/ro` | `Navigation` | - | Repair-order view (Navigation.onRo); dealerxt/repairOrder/{id}/details, /appointment/{id}/clearRO. | [OBSERVED] |Drive: route loads an iframe https://servicero.xtime.app.coxautoinc.com/dashboard?webKey=..&appEnv= ("Service RO" CSR app). CSR API calls observed: login.xtime.app.coxautoinc.com/rest/login/jwt/xsession (POST), csrapi.prod.xtimeapps.xtime.com/rest/config/ui?appEnv=prod&appSource=IND&appType=CSR, /rest/user/userdetails/SHeywood10687, /rest/config/app, /rest/user/scopeddealers/{userId}, /rest/log/writeLogEntry. This session saw "Application cannot be launched. Please check user permissions" (dealer lacks CSR permission).|
| `#DP/callList` | `outbound.callList.CallList` | - | Outbound call-list campaigns (outbound.callList.CallList) - Outbound module. | [OBSERVED] |Drive (router-driven): Call Center list screen; GET outbound/dealerCode/{DEALER}/programs/categories, /assignedAgents (500), /programs/stats -> paged {"content":[],"number":0,"totalElements":0,...}.|
| `#DP/agentCallList` | `outbound.callList.AudienceMemberList` | - | Audience-member list for an agent (outbound.callList.AudienceMemberList). | [OBSERVED] |Drive (router-driven): agent roster in outbound; GET outbound/team/getAgentList/{DEALER}?includeDefault=Y&includeInactive=true, tasks/taskStatus, tasks/workStatus.|
| `#DP/callListDetails` | `outbound.callList.CallListDetails` | - | Call-list detail / call task work item (outbound.callList.CallListDetails); dirty-guarded isCallListDetailsDirty. | [OBSERVED] |Drive (controller initCallListDetails called directly): GET dealerxt/{wk}/getDealerMarketingSMSConfig, outbound/dealerCode/{DEALER}/tasks/taskStatus, tasks/workStatus loaded for the detail grid; the outbound detail UI needs a call-list record from this dealer (empty call list).|
| `#DP/performance` | `outbound.performance.Performance` | - | Outbound performance dashboard (outbound.performance.Performance). | [OBSERVED] |Drive (router-driven): Program Performance screen; POST outbound/getOutboundPerformanceDashboard/{DEALER}/{from}/{to} ({"promotionCodeList":[]}) + POST outbound/getEligiblePromotionForDashboard/{DEALER} ({"channel":"CALL_CENTER","startDate":"MM/dd/yyyy","endDate":"MM/dd/yyyy"}).|
| `#DP/bdcMgmt` | `outbound.bdcMgmt.BdcMgmt` | - | Outbound BDC management metrics (outbound.bdcMgmt.BdcMgmt). | [OBSERVED] |Drive (router-driven): Call Center Performance screen; GET outbound/getBDCPerformaceReport/{DEALER}/?startDate&endDate (agentStats, columnData hooks).|
| `#DP/makeappointmentscreen` | `NewAppointment` | `/d7/scheduler/startappointment` | Start-appointment screen = customer search (NewAppointment controller, pageId startappointment). | [OBSERVED] | GET dealerxt/{wk}/customer/search?searchText=Happe&searchType=1&limit=500 |
| `#DP/ledger` | `Ledger` | `/d7/scheduler/workbook` | Appointment workbook / day-week ledger (Ledger controller, pageId workbook). | [OBSERVED] | GET /ledger/appointments?startDate=2026-12-21&endDate=2026-12-22&includeCancelledAppts=true&page=1&start=0&limit=25 and GET /ledger/carryover/list?currentDealerDate=2026-12-21&reconFlow=true |
| `#DP/addcustomer` | `Customer` | `/d7/scheduler/newcustomer` | New customer capture (Customer controller, pageId newcustomer). | [OBSERVED] |Drive: Add New Customer form (FIRST NAME, LAST NAME, phones, address, vehicle fields, SMS consent toggles, Save/Cancel).|
| `#DP/customers` | `customers.Customers` | `/d7/scheduler/customer` | Customer search results grid / customer 360 entry (customers.Customers, pageId customer). | [OBSERVED] | GET dealerxt/{wk}/customer/{personId}/getCustomer, upcomingAppointments, logs/priorityNotes, customer/getVehicleMileage, customer/getCustomerMktSMSOptInPref/{personId}. Hash token itself not recorded, attribution by payload. |
| `#DP/makeappointmentform` | `NewAppointment` | `/d7/scheduler/makeappointment` | Appointment booking form: services, transportation, timeslot, advisor (NewAppointment, pageId makeappointment). | [OBSERVED] | trims, registrationDate, services/vehicle/{vin}/recommended, appointment/new/info, transportOptions, advisors/availability, timeslot/availability, operatingTimeslots, appointment/timeslots, appointment/create |
| `#DP/confirmationpage` | `Appointment` | `/d7/scheduler/confirmation` | Booking confirmation; Appointment.loadMetrics. | [OBSERVED] | POST appointment/create -> confKey X05JKP3VF0 / reservationId 69445914235; then GET user/{userId}/dealer/{wk}/bookingStats (routeFn loadMetrics) and upcomingAppointments?excludeApptId=... |
| `#DP/convertlead` | `Lead` | - | Lead conversion (Lead controller, initLeadConversion). Shares makeappointmentform dirty guard. | [OBSERVED] |Drive (routeTo(convertlead) with an appointment record): lead-appointment variant of the appointment flow - GET appointment/{id}/details, getCustomer, transportOptions, trims, registrationDate, recommended, POST appointment/timeslots with appointmentId, upcomingAppointments, getCustomerMktSMSOptInPref, logs/priorityNotes, getVehicleMileage, servicepoints/mileagesNew, unscheduledservices, advisors/availability, attribute/getAttributes, operatingTimeslots, allMake/years, getGmRewardsInfo, models, trims, recommended. Screen "Convert a lead - Existing Appointment CONF# ...".|
| `#DP/modifyappointment` | `Appointment` | - | Edit an existing appointment (Appointment.onLedgerApptEdit, reloadUpdateAppointmentForm). | [OBSERVED] | GET appointment/X05BTJK40V/detailsByConfKey, appointment/timeslots with appointmentId, advisors/availability with appointmentId + selectedDateAndTime |
| `#DP/customer360` | `customers.360.Customer360` | `/d7/scheduler/customer` | Customer 360 shell (customers.360.Customer360), pageId customer. | [OBSERVED] | Same captured customer endpoints (getCustomer payload: contactInfo, customerPrivacy, preferredAdvisorId, orgUnitId). customers and customer360 share pageId /d7/scheduler/customer, so the two hash states cannot be separated from network capture alone. |
| `#DP/editvehicle` | `customer.Vehicle` | `/d7/scheduler/customer` | Edit vehicle form (customer.Vehicle.onVehicleSelected), pageId customer. | [OBSERVED] |Drive: Vehicle Edit form (color, license, mileage, VIN decode, make/year/model/trim/engine/drive/transmission, Update Vehicle).|
| `#DP/addvehicle` | `customers.360.AddVehicle` | `/d7/scheduler/customer` | Add vehicle form (customers.360.AddVehicle.showAddVehicleModule). | [OBSERVED] |Drive: Add Vehicle form from Customer 360 (Add Manually / VIN Decode tabs; same vehicle fields as edit + primary vehicle). VIN Decode -> GET vehicles/vin/{vin}/decode; save -> POST customer/vehicle/add (licenseNumber, year, make, model, color, vin, mileage, mileageDate, primaryVehicle, trim, engineType, engineSize, driveType, transmissionType, isDefault, isBizPortal, customerId, webkey, tokenId) -> new vehicleId created.|
| `#DP/editcustomer` | `Customer360` | `/d7/scheduler/customer` | Edit customer form (Customer360.onCustomerOptionSelected). | [OBSERVED] |Drive: Edit Customer form (phones, email, address, preferences, privacy checkboxes, loaner/valet, portal username/password) with Save -> POST customer/{userId}/updateCustomer JSON.|
| `#DP/addnotes` | `customers.360.AddNote` | `/d7/scheduler/customer` | Add note form (customers.360.AddNote.goToAddNote). | [OBSERVED] |Drive: Add Note form - EVENT dropdown (GENERAL / INTERNAL / CUSTOMER / SERVICE / PRIORITY NOTE), MESSAGE textarea 512 max, Save Note -> POST customer/log/add (eventType=21 for GENERAL).|
| `#DP/communication360` | `Customer360` | `/d7/scheduler/customer` | Customer 360 > communication tab/history (Customer360.onMenuOptionSelected). | [OBSERVED] |Drive: Customer 360 tab strip clicked (SNAPSHOT/CUSTOMER/COMMUNICATION/APPOINTMENT/VISITS/VEHICLES).|
| `#DP/noteadded` | `Customer360` | `/d7/scheduler/customer` | Post-note-save state (Customer360.notesAdded). | [OBSERVED] |Observed post-save state after Add Note save (customer/log/add then logs reload); router name noteadded, Customer360.notesAdded.|
| `#DP/appointments360` | `Customer360` | `/d7/scheduler/customer` | Customer 360 > appointments tab (Customer360.onMenuOptionSelected). | [OBSERVED] |Drive: Customer 360 APPOINTMENT tab - Upcoming/Past Appointments list with visit details.|
| `#DP/snapshotScreen` | `Customer360` | `/d7/scheduler/customer` | Customer 360 > snapshot tab (Customer360.onMenuOptionSelected). | [OBSERVED] |Drive: Customer 360 SNAPSHOT default tab (vehicles + RO history totals).|
| `#DP/logout` | `Navigation` | - | Logout action route (Navigation.onLogout); then /panama/business/preBusinessLogout.do -> Cox signin. | [OBSERVED] |Drive: Sign out in profile menu -> GET /panama/rest/security/logoutLocal + /panama/rest/mstr/logoutLocal -> https://signin.coxautoinc.com/logout?bridge_solution=xti -> https://login.xtime.com -> xtime.signin.coxautoinc.com/authorize?... (state ...).|
| `#DP/vehicletimeline` | `customers.timeline.ServiceTimeLine` | - | Vehicle service timeline (customers.timeline.ServiceTimeLine.showTimelineScreen). | [OBSERVED] |Drive: vehicle Timeline tab (Month/3 Months/Year, RO History, Today/Future) + recommended/upcoming services, cvshInfo, VolvoVIDAInfo, partsShippngInfo, warranty calls.|

Notes on the table:
- `controller:"customer.Vehicle"` (editvehicle) has no `DP.controller.customer.Vehicle` class in the bundle; the closest defined class is `DP.controller.customer.CustomerVehicle`, and `DP.controller.Vehicle` exists. `controller:"Customer360"` (editcustomer/communication360/noteadded/appointments360/snapshotScreen) likewise has no exact class; the defined class is `DP.controller.customers.360.Customer360`. Treat those five/six entries as alias-resolved.
- Routes with `hideOnDestroy:true`: `dashboard`, `tour`, `ro`, `ledger`.
- Dirty-state guards (`dirtyFn`) exist for: `callListDetails`, `makeappointmentscreen` (isQuickAddDirty), `addcustomer`, `makeappointmentform` + `convertlead` + `modifyappointment` (isMakeAppointmentFormDirty), `editvehicle`, `addvehicle`, `editcustomer`, `addnotes`. The matching user prompt strings are `dp.component.unsaved_data_confirm` ("You have unsaved data. Are you sure you want to continue?") and `dp.component.scheduling_appointment_leave_page` ("You are currently scheduling an appointment. Do you want to leave this page?").
- Reload hooks: `makeappointmentform.reloadNewAppointmentForm`, `modifyappointment.reloadUpdateAppointmentForm`.
- `logout` has no `defaultConf`; it uses `fnName:"onLogout"`.
- `routeTo("<route>")` is the internal navigator; 28 distinct targets appear in the bundle (all route keys except `login` and `logout`).
- Deep-link entry points into the SPA come from interactive/auth callbacks (`extCallbackFns.routeToCustomerSearchScreen`, deep-link keys `timeline_defer`, `snapshot_defer`, `visits_defer`, `sms_defer`).

### pageId map (analytics/legacy mapping, 9 distinct values)

| pageId | routes mapped to it |
|---|---|
| `/d7/scheduler/dashboard` | `dashboard` |
| `/d7/scheduler/twtdashboard` | `twt_dashboard` |
| `/d7/scheduler/releasenotes` | `release_notes` |
| `/d7/scheduler/startappointment` | `makeappointmentscreen` |
| `/d7/scheduler/workbook` | `ledger` |
| `/d7/scheduler/newcustomer` | `addcustomer` |
| `/d7/scheduler/customer` | `customers`, `customer360`, `editvehicle`, `addvehicle`, `editcustomer`, `addnotes`, `communication360`, `noteadded`, `appointments360`, `snapshotScreen` |
| `/d7/scheduler/makeappointment` | `makeappointmentform` |
| `/d7/scheduler/confirmation` | `confirmationpage` |

12 of the 30 routes carry no pageId (`login`, `tour`, `ro`, `callList`, `agentCallList`, `callListDetails`, `performance`, `bdcMgmt`, `convertlead`, `modifyappointment`, `logout`, `vehicletimeline`).

## 3. Portal HTML pages (server-rendered entries, not SPA routes)

| Path | Role | Evidence |
|---|---|---|
| `/panama/` (also `/panama/index.html`) | DealerSelector portal (post-login dealer/portal picker) | session ground truth; bundle: `XT.common.dealerselector.*` (`xt_common_dealer_selector`, `XT.common.dealerselector.controller.DealerSelector`) |
| `/panama/dealerselector/index.html` | DealerSelector page, also the redirect target when an appointment can no longer be created ("appt_has_not_been_canceled_refresh" popup button does `window.location.href="/panama/dealerselector/index.html"`) | bundle (`all-classes.js`) |
| `/panama/extjs/scheduling/index.html?webKey=...` | The Scheduler SPA documented above (extjs/ folder = ExtJS app root; `appdir/`, `approot/` are its build folders) | session ground truth, `index.html` |
| `/panama/config/index.html?company={companyId}#/reports`, `...?company={companyId}#/company` | Configure Portal (company-level config), reached from the Consistent-company redirect helpers `companyManualRedirect` / `pricingGroupsManualRedirect` | bundle |
| `/panama/business/preBusinessLogout.do` | Logout landing (then Cox signin). Referenced as default for localization key `dp.login.app.logout.url` | bundle + session ground truth |
| `/panama/business/preDeeplink.do?&w={webKey}&pt=` (scheduling), `&pt=m7` (marketing), `&pt=cfg7` (configure), `&pt=out7` (outbound), `&act=rep` (reports) | Portal switcher hop used by `changePortal()` in the DealerSelector controller | bundle |
| `/panama/bridge/selfReg` | Bridge ID self-registration, opened by the `xt_common_action_bar` "Sign up" button (`window.open("/panama/bridge/selfReg","blank")`) | bundle |

Portal enum stored in `XT.common.dealerselector.Statics`: `SCHEDULING, MARKETING, CONFIGURE, OUTBOUND, REPORTS, CATALOGS, QUOTING`. DealerSelector also calls `/panama/rest/dealers/{webKey}/metrics`, `/panama/rest/dealers/{webKey}/scheduling/portalInfo?tokenId=...`, `/panama/rest/dealerxt/{webKey}/getLaunchUrl` and `/panama/rest/dealers/{webKey}/data`.

## 4. Consumer / external surfaces

| Surface | Host / URL | Where it appears |
|---|---|---|
| Consumer self-check-in / consumer scheduling link | `consumer.xtime.com/scheduling?reservationId=&webKey=&selfcheckin=true` | session ground truth; bundle renders `selfCheckInTpl` ("self-chekin-link" anchor with `{selfCheckInLink}` in a new tab) on appointment detail |
| Dealership self check-in | `dealership.selfcheckin.com` | session ground truth |
| Dealer portal OAuth login | `login.xtime.app.coxautoinc.com` (`/app/config` -> `loginUrl`, `bridgeLogoutUrl` = `https://login.dealertrack.com/logout/`) | captured `/app/config` response |
| Cox signin form | `xtime.signin.coxautoinc.com` | session ground truth |
| My Settings | `user-settings.coxautoinc.com` | session ground truth |
| Cox bridge user-details | `https://signin.coxautoinc.com/bridgebar/user-details/mine?solutionId={xti|xti_qa}&bridgeEnv={prod|qa}&sessionId=...&language=en` (host-suffix derivation: `window.location.host.replace(/^[^.]+./,"")`; `&partition=NON_PROD` in QA) | bundle |
| OE (vehicle image / OE host) | internal `http://xmm.prod.xtimeapps.xtime.com/oe`, external `https://xmmext-prod.xtimeapps.xtime.com/oe`; image endpoint `/oe/getVehicleImage?make=&model=&year=&countryCode=` (captured 3x, host xmmext-prod.xtimeapps.xtime.com) | captured `/app/config` + captured calls |
| Service quoting | `https://servicequoting.xtime.com` (`serviceQuotingPortalUrl`) | captured `/app/config` |
| Rideshare | `https://rideshare.xtimeapps.xtime.com` (`rideshareHostPattern`) | captured `/app/config` |
| Pricing UI | relative `/xpricing` (`DP.Config.XPRICING_UI_URL`) | `DP.Config` |
| Print/report server | relative `/nodejsprint` (`DP.Config.REPORTS_URL`); dealer selector variant `/oe/rest/services/printreporturl/2` and `{host}/rest/services/printreporturl/2`; static host `/panama/xtui` (`STATIC_HOSTING_URL`, e.g. `/panama/xtui/MANIFEST.MF`) | `DP.Config` + bundle |
| Contact-us | `http://xtime.com/about/contact-us/` (`CONTACT_US_URL`) | `DP.Config` |
| Support form | `http://xtime.zendesk.com/anonymous_requests/new` (default alternative for `dp.application.support_url`) | bundle localization |

## 5. Cox shared header (chrome above every SPA screen)

Assembled by `XT.common.header.Main` (`xtype:"xt_common_header_main"`), which owns the flags `bridgeSsoEnabled`, `bridgeSsoEligible`, `bridgeBarUrl`, `bridgeKeepAliveUrl`, `bridgeUserCode`, `bridgeEnvironment`, `solutionGroupCode`, `enableCsrApp`, `userId`, `userType`, `userName`, `webKey`, `locale`, `countries`, `displayMotd`, `msgOf...`. Values come from the captured `/panama/rest/app/config` (`bridgeSsoEnabled:true`, `coxBridgeSolutionGroupCode:"xti"`, `bridgeBarUrl:""`, `bridgeKeepAliveUrl:""`, `bridgeLogoutUrl:"https://login.dealertrack.com/logout/"`, `environment:""`, `coxBridgeEnv:""`) and `/dealers/{wk}/settingsDP` (`bridgeSsoEnabled:true`, `bridgeSolutionGroupCode:"xti"`, `chatEnabled:"N"`, `chatContextMode:"All"`).

### 5.1 Bridge bar / app switcher
- Class `XT.common.sso.view.BridgeBar` (`xtype:"xt_common_bridge_bar"`), height 35, mounts `<div id="bridge-bar"></div>` and loads the external Cox script from `bridgeBarUrl` with query `solutionGroupCode=XTI&language={en}&env=...`, then waits for the injected element to emit `initialized`.
- Because `bridgeBarUrl` is `""` for this dealer, the switcher markup itself is not in the ExtJS/React bundles: **no `vAuto` literal exists anywhere in `all-classes.js` or `react-bundle.js`**. The live app switcher (observed: vAuto / Xtime / "Attach more solutions") is produced by that externally loaded Cox bridge script. Only its host seam is evidenced here.
- Supporting classes: `XT.common.sso.view.BridgeIDPopup` (`xtype:"xt_common_bridge_id_popup"`, payload "Bridge ID is a single sign-on gateaway to all your Cox Automotive digital solutions, including Dealer.com and Dealertrack..."), `XT.common.sso.view.ActionBar` (`xt_common_action_bar`: "Login once, everywhere", "Sign up" -> `/panama/bridge/selfReg`, "What's Bridge ID").
- When `bridgeSsoEligible` is false, `BridgeBar.setBridgeUserCode` can still be fed by `https://signin.coxautoinc.com/bridgebar/user-details/mine?...` (see 4).

### 5.2 Header top row (`XT.common.header.Top`, xtype `xt_common_header_top`)
Items pushed in this order (bundle code):
1. `itemId:"dealership"`, cls `dealership`, text `defaultDealershipText` (current dealer / opens dealer selector).
2. flex spacer.
3. `getCommsLogCfg` -> cls `comms-log`, itemId `commsLog`, width 44, `hidden:!showCommsLog`, title/aria-label "Comms Log", keyboard (Space/Enter) handled.
4. `itemId:"user"`, cls `user`, text `defaultUserText`, minWidth 200, `menu:{align:"tl-bl?",syncWidthToButton:true, items:userMenu}` - the profile menu.
5. if `showTwtDashboard`: `itemId:"twtDashboardBtn"`, width 40, an Ext `react-component` rendering `window.xtimeReactScheduling.MsgCount` with `b.twtConfigs`; `twtConfigs.onIconClick` = `showTwtDashboardFn`; badge template `<div class="messages-count" data-badge="{count}"></div>` updated by `updateMessagesCount(n)`. This is the notifications/messages badge.
6. if `showInboundCallLog`: cls `inbound-call`, itemId `inboundCallLog`, width 40, menu = inbound call log form (`XT.common.header.InboundCallLog`, xtype `inbound_call_log`, 500x250, labels Call Type / Reference / Notes / Reason for Call / Name of Person ...). Source data: `/dealerxt/{wk}/inboundCallLists`.
7. unless `noFavoritesLinks`: cls `favorites`, itemId `favorites`, width 40, menu from `/commonxt/{wk}/favoritelinks` (captured: `data:[]` for this dealer).
8. unless `noHelpButton`: cls `help`, itemId `help`, width 70, text `defaultHelpText`, menu = help links (Xtime University, Knowledge Base, Customer Support - `dp.component.xtime_university`, `dp.component.knowledge_base`, `dp.component.customer_support`).
9. unless basic/full scheduler or csr app: the Xtime logo component (width 141).

Below the top row: `XT.common.header.Motd` (`xt_common_header_motd`) shows Message Of The Day - captured payload `{"backgroundColor":"#FF0000","fontColor":"#FFFFFF","messageOfTheDay":"DID YOU RECOMMEND MAINTENANCE!","success":true}` from `/dealerxt/{wk}/messageOfTheDay`; event `close_motd` -> `onMotdClose`.

### 5.3 Header bottom row (`XT.common.header.Bottom`, xtype `xt_common_header_bottom`)
- `itemId:"navigation"` + `navigationMenu` (Text `defaultNavigationText`, align `tl-bl?`, xOffset 10, yOffset -16) is the module/app switcher inside the product. `getNavigationMenuItems()` builds its entries in this order, conditioned on dealer/user flags: `marketing` (needs `isMarketingPortalEnabled` + mode in Y/P/T/L), `configure` (`isConfigureEnabled`), `outbound` (`isOutboundEnabled`), "SCHEDULING" (only when current portal is reports/outbound), `reports` (`isReportsEnabled`), `catalogs` (`itemId:"pricingAppLink"`, needs `hasCatalogManagerAdmin`), `quoting` (`itemId:"quotingAppLink"`, needs `hasServiceQuotingPermission` + `isServiceQuotingAppEnabled`), `vin_solutions` (needs `isVinSolutions`), `inspect2` (needs `isInspect2Enabled` + permission `SERVICEPRO_INSPECT_USER`).
- Localized labels in that menu map: Catalogs, Quoting, Configure, Outbound, Strategist, Technician, Customers, New Appointment, Dashboard, Workbook, Reports, Xtime Classic, Log out, Tour, Call List, Performance, BDC Mgmt, Vin Solutions, Inspect, Xtime University, Knowledge Base, Customer Support.
- `tabs` (role=tab) follow the navigation menu, then buttons - this is where per-screen tabs (e.g. Ledger tabs) are injected; `replaceTabs()` rebuilds them.

### 5.4 Profile menu (`XT.common.header.XtUserProfile`, xtype `xt_user_profile`)
- Panel (`cls:"xt-user-profile"`, 395 px fields, maxLength 128) with labels: Username, First Name, Last Name, CC Code, Country, Email, Work Phone, Mobile Phone, Employee Number, Reset My Password, Override Code. Static `OVERRIDE_CODE_DIGIT_LENGHT:6`; texts "Your override code is", "Override Code", "Code must be six numbers", "This field must be a number. Please try again."; selecting Reset My Password logs the user out of Xtime into the reset flow.
- Backing calls (static from bundle): `POST /panama/rest/user/infoNew` (`id`), `/panama/rest/user/dealer/{webKey}/details`, `/panama/rest/user/dealer/{webKey}/details/update`, `/panama/rest/user/scopedDealers`, `/panama/rest/cmpny/scopedCompaniesForUser`, `/panama/rest/businessUser/{username}/ccDealerList`.
- Dealer switching: `XT.common.dealerselector.controller.DealerSelector` (`xt_common_dealer_selector`, `xt_common_dealer_selector_inline_select`) and `/panama/rest/dealerxt/{webKey}/getLaunchUrl` when schema+portal change.

### 5.5 React components exposed to the ExtJS header/screens
`window.xtimeReactScheduling` (assigned inside react-bundle.js) exports: `MsgCount`, `MsgCenter`, `ManagerOverride`, `OEMCustomerSearchComponent`, `AuditLogComponent`, `NewReportsLauncher`, `InboundCallLogging`, `RideShareDrawerComponent`, `LuxeValetComponent`, `ClutchLoaner`, `UIComponents`, `__InterstateThemeProvider`, `__interstateThemeRegistry`. ExtJS consumes them through `{xtype:"react-component", render: ... React.createElement(...)}`.

## 6. Counts for this document

- SPA hash routes in the route map: **30** (30 [OBSERVED] / 0 [STATIC]).
- Distinct pageIds: **9**; routes with no pageId: 12.
- Portal pages table: 7 rows - 5 from ground truth (`/panama/`, `/panama/dealerselector/index.html`, `/panama/extjs/scheduling/index.html`, `/panama/config/index.html`, `/panama/business/preBusinessLogout.do`) + 2 bundle-evidenced (`/panama/business/preDeeplink.do` variants, `/panama/bridge/selfReg`).
- Consumer/external surfaces table: 13 rows.
- Cox shared-header components described: `XT.common.sso.view.BridgeBar`, `BridgeIDPopup`, `ActionBar`, `XT.common.header.Main`, `Top`, `Bottom`, `Motd`, `XtUserProfile`, `InboundCallLog`, `Menu`, `SimpleButton`, plus 13 `window.xtimeReactScheduling` exports.
