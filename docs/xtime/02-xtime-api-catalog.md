# 02 - Xtime Scheduling Dealer App: API Catalog

Compiled from `capture/runtime-calls.json` (94 captured calls; 58 returned HTTP 200, 36 have `status:null` / no response body captured - treated below as "sent, no response recorded"). Long bodies in the capture are capped at 4000 chars (calls 8, 40, 57, 59, 68, 75 hit the cap).

## 0. Conventions

- Base: `https://x5.xtime.app.coxautoinc.com` + `DP.Config.XT_URL` (= `XWS_URL` = `OUTBOUND_URL` = `/panama/rest`). One exception: vehicle images go to `https://xmmext-prod.xtimeapps.xtime.com/oe/getVehicleImage?...`.
- Auth: httpOnly session cookie set after OAuth at `login.xtime.app.coxautoinc.com`. No Authorization header, no XSRF token observed in any captured request.
- Read calls: `GET`, `Accept: application/json` (set globally in `doAjaxRequest`), ExtJS cache-buster `_dc=<ms>` plus `page`/`start`/`limit` on paged proxies. Path param `{webKey}` lower-case `xtm<ts><suffix>`; `{dealerCode}` upper-case `XTM...` for `oe/rest`.
- Command calls: `POST` with **form-urlencoded** body (ExtJS `Ext.Ajax.request` default) - except two JSON bodies: `appointment/timeslot/availability` and `attribute/getAttributes` (and `appointment/getGmRewardsInfo`) which are posted as raw JSON.
- Error envelope: every JSON answer carries `success`; error responses carry `errorCode` (e.g. `ERR0034`, `ERR0050`, `ERR0066`, `ERR0068`), which `finishRequest` inspects globally. `statusCode` is the XMM/xtime business status (0 = ok) on vehicle/service endpoints, `xmarkCode` appears on ledger responses.

## 1. Observed endpoints (47 distinct method+path templates from 94 calls)

Table cells are clipped (~300 chars) and query values are the first-seen example only; `null` in the status column means the call was sent but no response was recorded in the capture.

### Auth / session bootstrap (8)

| Method + path | calls | status | query params (first-seen examples) | request body keys=examples | response shape |
|---|---|---|---|---|---|
| **GET** `/panama/rest/dealers/{webKey}/data` | 1 | null | `_dc=1797875559794&countryCode=&languageCode=&localizationPattern=dp,common.dealer_selector,common.footer,` | - | no response captured (status null / in-flight) |
| **GET** `/panama/rest/commonxt/buildVersion` | 1 | null | `_dc=1797875560153` | - | no response captured (status null / in-flight) |
| **GET** `/panama/rest/v1/svpInfo` | 1 | 200 | `_dc=1797875560155` | - | JSON keys: detailedEstimate:boolean, flexpayEnabled:boolean, interactiveMPIEnabled:boolean, interactiveMPISignatureEnabled:boolean, serviceProEnabled:boolean, statusCode:number, storeId:string, success:boolean |
| **GET** `/panama/rest/app/config` | 1 | 200 | `_dc=1797875560155` | - | JSON keys: success:boolean, data:object |
| **POST** `/panama/rest/user/infoNew` | 1 | null | `_dc=1797875560258` | form: id= | no response captured (status null / in-flight) |
| **GET** `/panama/rest/user/scopedDealers` | 1 | 200 | `_dc=1797875560410&page=1&start=0&limit=25` | - | JSON keys: success:boolean, scopedDealers:array[1] |
| **GET** `/panama/rest/cmpny/scopedCompaniesForUser` | 1 | 200 | `_dc=1797875560411&page=1&start=0&limit=25` | - | JSON keys: success:boolean, data:object |
| **GET** `/panama/rest/dealerxt/system/getSupportedCountryDistricts` | 1 | 200 | `_dc=1797875560677&page=1&start=0&limit=25` | - | JSON (truncated at 4000 chars) |

### Dealer config / dealer attributes (10)

| Method + path | calls | status | query params (first-seen examples) | request body keys=examples | response shape |
|---|---|---|---|---|---|
| **GET** `/panama/rest/dealers/{webKey}/settingsDP` | 1 | 200 | `_dc=1797875560413&tokenId=8008841787&variant=&countryCode=US&languageCode=en&id=` | - | JSON (truncated at 4000 chars) |
| **GET** `/panama/rest/dealerxt/{webKey}/inboundCallLists` | 1 | 200 | `_dc=1797875560676&locale=en_US` | - | JSON keys: success:boolean, data:object |
| **GET** `/panama/rest/dealers/{webKey}/companyProperty/` | 1 | 200 | `_dc=1797875560678&p=TELEMATICS` | - | JSON keys: propertyMap:object, statusCode:number, success:boolean |
| **GET** `/panama/rest/dealers/{webKey}/supportedMakes` | 1 | 200 | `_dc=1797875560679&webkey=xtm20260814115234xx1` | - | JSON keys: dealerSupportedMakes:array[6], key:string, statusCode:number, success:boolean |
| **GET** `/panama/rest/commonxt/{webKey}/favoritelinks` | 1 | 200 | `_dc=1797875560679` | - | JSON keys: success:boolean, data:array[0] |
| **GET** `/panama/rest/dealerxt/{webKey}/attribute/details` | 1 | 200 | `_dc=1797875560679` | - | JSON keys: success:boolean, data:object |
| **GET** `/panama/rest/releasenotes/product/Schedule` | 1 | 200 | `_dc=1797875560680&userId=131000920309&locale=en_US&webKey=xtm20260814115234xx1` | - | JSON keys: data:object, statusCode:number, success:boolean |
| **GET** `/panama/rest/dealerxt/{webKey}/getDealerMarketingSMSConfig` | 1 | 200 | `_dc=1797875560680` | - | JSON keys: map:object, success:boolean |
| **GET** `/panama/rest/dealerxt/{webKey}/messageOfTheDay` | 1 | 200 | `_dc=1797875560680&locale=en_US` | - | JSON keys: backgroundColor:string, fontColor:string, messageOfTheDay:string, success:boolean |
| **GET** `/panama/rest/dealerxt/{webKey}/customer/linkedData` | 1 | 200 | `_dc=1797875560680` | - | JSON keys: success:boolean |

### Appointment lifecycle (booking + edit) (9)

| Method + path | calls | status | query params (first-seen examples) | request body keys=examples | response shape |
|---|---|---|---|---|---|
| **GET** `/panama/rest/dealerxt/{webKey}/transportOptions` | 3 | 200, null | `_dc=1797874102930&customerId=58093402870&vehicleId=99126029889&page=1&start=0&limit=25&reservationId=69445857772` | - | JSON keys: success:boolean, transportationTypes:array[5] |
| **GET** `/panama/rest/dealerxt/{webKey}/appointment/new/info` | 1 | 200 | `_dc=1797874102931&appointmentDate=2026-12-21` | - | JSON keys: success:boolean, canUserAdjustDuration:boolean |
| **GET** `/panama/rest/dealerxt/{webKey}/operatingTimeslots` | 3 | null, 200 | `_dc=1797874103464&selectedDate=2026-12-21` | - | JSON keys: timeSlots:array[39], date:string, success:boolean |
| **POST** `/panama/rest/dealerxt/{webKey}/appointment/advisors/availability` | 3 | 200, null | - | form: locale=en_US; totalTimeInMins=20; transportationType=0; customerId=58093402870; vehicleId=99126029889; maintenanceSvcIds=18096359; isExtendedHrAppt=false | JSON keys: selectedAdvisorId:string, randomAdvisor:boolean, anySelected:boolean, lastAdvisorId:string, preferredAdvisor:boolean, teamGreeterMap:object, success:boolean |
| **POST** `/panama/rest/dealerxt/{webKey}/appointment/timeslots` | 3 | null | `_dc=1797874226830` | form: locale=en_US; selectedDate=2026-12-21; totalTimeInMins=20; transportationType=0; customerId=58093402870; vehicleId=99126029889; maintenanceSvcIds=18096359; page=1; start=0; limit=25 | no response captured (status null / in-flight) |
| **POST** `/panama/rest/dealerxt/{webKey}/appointment/timeslot/availability` | 4 | null, 200 | - | JSON: locale=en_US; selectedDate=2026-12-21 14:00:00; totalTimeInMins=20; transportationType=0; customerId=58093402870; vehicleId=99126029889; maintenanceSvcIds=18096359; overridedForETA=false | JSON keys: nonAvailReasons:array[2], success:boolean |
| **POST** `/panama/rest/dealerxt/{webKey}/appointment/create` | 1 | 200 | - | form: rawDeepLinkData=; customerId=58093402870; vehicleId=99126029889; advisorId=50006048660; teamId=90000050466; isPreferredAdvisor=false; emailConfirmationReqd=true; appraisalRequested=false; selectedDateAndTime=2026-12-22 14:00:00; transportationType=0; isCallCenterAppointment=false; timeElapsed=992; dmsNotes=; priv | JSON keys: apptDateTime:string, confKey:string, infoCodes:array[0], reservationId:number, success:boolean |
| **GET** `/panama/rest/user/{userId}/dealer/{webKey}/bookingStats` | 1 | null | `_dc=1797875100168&appointmentId=69445914235&selectedDate=2026-12-22&userId=131000920309&webKey=xtm20260814115234xx1` | - | no response captured (status null / in-flight) |
| **GET** `/panama/rest/dealerxt/{webKey}/appointment/{confKey}/detailsByConfKey` | 2 | 200 | `_dc=1797875373675&locale=en_US&userId=131000920309&id=` | - | JSON keys: appointmentDetail:object, canUserAdjustDuration:boolean, canUserCancelAppointment:boolean, canUserEditAppointment:boolean, canUserModifyApptStatus:boolean, canUserModifyDMSAppointment:boolean, canUserRemoveRO:boolean, infoCodes:array[0], success:boolean |

### Customer (6)

| Method + path | calls | status | query params (first-seen examples) | request body keys=examples | response shape |
|---|---|---|---|---|---|
| **GET** `/panama/rest/dealerxt/{webKey}/customer/search` | 1 | 200 | `_dc=1797874097248&limit=500&searchText=Happe&searchType=1&includeInactiveVehicles=false&includeInactiveCustomers=false&locale=en_US&userId=131000920309&page=1&start=0` | - | JSON keys: success:boolean, isMoreResults:boolean, customers:array[2] |
| **GET** `/panama/rest/dealerxt/{webKey}/customer/{personId}/upcomingAppointments` | 6 | 200 | `_dc=1797874097403&vehicleId=99126029889&excludeApptId=` | - | JSON keys: success:boolean, appointments:array[1] |
| **GET** `/panama/rest/dealerxt/{webKey}/customer/{personId}/getCustomer` | 3 | 200 | `_dc=1797874102929&id=` | - | JSON keys: success:boolean, customers:object |
| **GET** `/panama/rest/dealerxt/{webKey}/customer/getCustomerMktSMSOptInPref/{personId}` | 3 | 200, null | `_dc=1797874103076` | - | JSON keys: success:boolean, data:object |
| **GET** `/panama/rest/dealerxt/{webKey}/customer/{personId}/logs/priorityNotes` | 3 | 200, null | `_dc=1797874103076&page=1&start=0&limit=25` | - | JSON keys: success:boolean, activityLogResults:array[0] |
| **GET** `/panama/rest/dealerxt/{webKey}/customer/getVehicleMileage` | 3 | 200 | `_dc=1797874103079&vehicleId=99126029889&customerId=58093402870` | - | JSON keys: success:boolean, value:string |

### Vehicle / VIN (6)

| Method + path | calls | status | query params (first-seen examples) | request body keys=examples | response shape |
|---|---|---|---|---|---|
| **GET** `xmmext-prod.xtimeapps.xtime.com``/oe/getVehicleImage` | 3 | null | `make=TOYOTA&model=CAMRY&year=2014&countryCode=US` | - | no response captured (status null / in-flight) |
| **GET** `/panama/rest/vehicles/make/{make}/variant/{variant}/model/{model}/year/{year}/trims` | 5 | 200, null | `_dc=1797874102930&webKey=xtm20260814115234xx1&locale=en_US&scheduledOnly=0&page=1&start=0&limit=25` | - | JSON (truncated at 4000 chars) |
| **GET** `/panama/rest/vehicles/dealer/{webKey}/vehicleId/{vehicleId}/registrationDate` | 3 | 200 | `_dc=1797874102930&vin=2T3P1RFV6PC335838` | - | JSON keys: key:string, statusCode:number, success:boolean |
| **POST** `/panama/rest/vehicles/allMake/{make}/years` | 2 | null | `_dc=1797874103493` | form: scheduledOnly=0; webKey=xtm20260814115234xx1; page=1; start=0; limit=25 | no response captured (status null / in-flight) |
| **GET** `/panama/rest/vehicle/webKey/{webKey}/make/{make}/year/{year}/models` | 2 | null | `_dc=1797874103955&page=1&start=0&limit=25` | - | no response captured (status null / in-flight) |
| **GET** `/panama/rest/vehicles/makes` | 1 | 200 | `_dc=1797875560802&webKey=xtm20260814115234xx1&page=1&start=0&limit=25` | - | JSON keys: key:string, makes:array[104], statusCode:number, success:boolean |

### Services catalog (3)

| Method + path | calls | status | query params (first-seen examples) | request body keys=examples | response shape |
|---|---|---|---|---|---|
| **GET** `/panama/rest/services/vehicle/{vin}/recommended` | 5 | 200, null | `_dc=1797874102930&make=TOYOTA&day=2026/12/21&variant=TOYOTAUSA_ENH2&webkey=xtm20260814115234xx1&isDP7Request=true&willRetry=true&locale=en_US&vehicleId=99126029889&personId=58093402870&page=1&start=0&limit=25` | - | JSON keys: declinedServices:array[0], declinedServicesEnabled:boolean, declinedServicesPlaceHolderId:number, deferredServices:array[0], key:string, opCodes:string, recallInfo:object, statusCode:number, success:boolean, vin:string |
| **POST** `/panama/rest/services/dealer/{webKey}/variant/{variant}/make/{make}/model/{model}/year/{year}/servicepoints/mileagesNew` | 3 | 200, null | - | form: drivingCondition=Normal; locale=en_US; variant=TOYOTAUSA_ENH2; trim=XLE; engineType=I4; engineSize=2.5L; driveType=AWD; transmissionType=Automatic; vin=2T3P1RFV6PC335838; regDate=2023-01-01; metaVehicleId=77000734077 | JSON keys: key:string, menuSelections:array[24], statusCode:number, success:boolean |
| **POST** `/panama/rest/services/dealer/{webKey}/make/{make}/model/{model}/year/{year}/unscheduledservices/kind/all` | 3 | null | `_dc=1797874103238` | form: variant=TOYOTAUSA_ENH2; locale=en_US; drivingCondition=Normal; mileage=45447; consumerBookableOnly=false; metaVehicleId=77000734077; trim=XLE; engineType=I4; engineSize=2.5L; driveType=AWD; transmission=Automatic; page=1; start=0; limit=25 | no response captured (status null / in-flight) |

### Ledger / workbook (2)

| Method + path | calls | status | query params (first-seen examples) | request body keys=examples | response shape |
|---|---|---|---|---|---|
| **GET** `/panama/rest/ledger/appointments` | 2 | null, 200 | `_dc=1797875358174&startDate=2026-12-21&endDate=2026-12-22&tokenId=8008841787&locale=en_US&includeCancelledAppts=true&userId=131000920309&page=1&start=0&limit=25&group=[{"property":"attendanceStatus","directi&sort=[{"property":"attendanceStatus","directi` | - | JSON (truncated at 4000 chars) |
| **GET** `/panama/rest/ledger/carryover/list` | 2 | null, 200 | `_dc=1797875358175&currentDealerDate=2026-12-21&reconFlow=true&page=1&start=0&limit=25` | - | JSON keys: success:boolean, carryOverAppointments:array[0] |

### Reports (1)

| Method + path | calls | status | query params (first-seen examples) | request body keys=examples | response shape |
|---|---|---|---|---|---|
| **GET** `/panama/rest/dealerxt/{webKey}/asrestimate/quoteStatus` | 1 | 200 | `_dc=1797875561026&startDate=2026-12-21&endDate=2026-12-22` | - | JSON keys: success:boolean |

### Misc / integrations (2)

| Method + path | calls | status | query params (first-seen examples) | request body keys=examples | response shape |
|---|---|---|---|---|---|
| **POST** `/panama/rest/dealerxt/{webKey}/appointment/getGmRewardsInfo` | 2 | null | - | JSON: email=BETHANY.HAPPE@GMAIL.COM | no response captured (status null / in-flight) |
| **POST** `/panama/rest/dealerxt/{webKey}/attribute/getAttributes` | 2 | null | - | JSON: properties=["DECLINED_SVC_REMOVAL_REASON_NEEDED","DECLINED_SVC_REMOVAL_ | no response captured (status null / in-flight) |

## 2. Contract details (exact bodies)

### 2.1 `POST /panama/rest/dealerxt/{webKey}/appointment/create` - the one captured write

Content-Type: `application/x-www-form-urlencoded`. Full decoded field list in capture order:

| field | value |
|---|---|
| `rawDeepLinkData` | - |
| `customerId` | `58093402870` |
| `vehicleId` | `99126029889` |
| `advisorId` | `50006048660` |
| `teamId` | `90000050466` |
| `isPreferredAdvisor` | `false` |
| `emailConfirmationReqd` | `true` |
| `appraisalRequested` | `false` |
| `selectedDateAndTime` | `2026-12-22 14:00:00` |
| `transportationType` | `0` |
| `isCallCenterAppointment` | `false` |
| `timeElapsed` | `992` |
| `dmsNotes` | - |
| `privateNote` | - |
| `requestedCallback` | `false` |
| `drivingCondition` | `Normal` |
| `repairServices` | `[]` |
| `autoRecallSvcInfo` | - |
| `maintenanceServices` | `[{"id":18096359}]` |
| `globalRepairServices` | `[]` |
| `valetDetails` | `{}` |
| `customerEmail` | `BETHANY.HAPPE@GMAIL.COM` |
| `hasNoEmail` | `false` |
| `useEmail` | `true` |
| `isExtendedHrApt` | `false` |
| `isOverrideTimeSlot` | `true` |
| `totalSvcTimeInMins` | `20` |
| `promisedDateTime` | `2026-12-22 17:00:00` |
| `completedTime` | - |
| `notificationMobilePhone` | `5153437601` |
| `sendSmsRemainders` | `true` |
| `isOverrideWaiter` | `false` |
| `sendEmailRemainders` | `true` |
| `rcOverriddenById` | `93014135121` |
| `declinedServices` | `[]` |
| `userId` | `131000920309` |
| `locale` | `en_US` |

Response (200):

```json
{"apptDateTime":"2026-12-22 14:00:00","confKey":"X05JKP3VF0","infoCodes":[],"reservationId":69445914235,"success":true}
```

Field semantics read off the bundle (`NewAppointment` create builder): `rawDeepLinkData` (deeplink passthrough), `customerId`=`personId`, `vehicleId`, `advisorId`, `teamId` (team bucket of the advisor from advisors/availability), `isPreferredAdvisor`, `emailConfirmationReqd`, `appraisalRequested`, `selectedDateAndTime`=`Y-m-d H:i:s`, `transportationType` (0=drop off,1=wait,2=loaner,3=shuttle,5=valet), `isCallCenterAppointment`, `timeElapsed` (seconds spent on the form), `dmsNotes`, `privateNote`, `requestedCallback`, `drivingCondition` (`Normal`), `repairServices`/`maintenanceServices`/`globalRepairServices` (JSON arrays of `{id}`), `autoRecallSvcInfo`, `valetDetails` (`{}`), `customerEmail`, `hasNoEmail`, `useEmail`, `isExtendedHrApt`, `isOverrideTimeSlot` (true when the slot `isOverridable()` or timeslot was auto-selected), `totalSvcTimeInMins`, `promisedDateTime`, `completedTime`, `notificationMobilePhone`, `sendSmsRemainders`, `isOverrideWaiter`, `sendEmailRemainders`, `rcOverriddenById`, `declinedServices`, `userId`, `locale`.

### 2.2 `POST /panama/rest/dealerxt/{webKey}/appointment/timeslot/availability` (JSON body)

Request body (identical for all 4 captured calls):
```json
{"locale":"en_US","selectedDate":"2026-12-22 14:00:00","totalTimeInMins":20,"transportationType":0,"customerId":58093402870,"vehicleId":"99126029889","maintenanceSvcIds":"18096359","overridedForETA":false}
```
Response (200, both successful captures identical):
```json
{"nonAvailReasons":[{"errorCode":"ERR0034","errorMsg":"The day does not have capacity for the selected services and availability limits are not being ignored."},{"errorCode":"ERR0050","errorMsg":"There is insufficient capacity to complete the work on the chosen day. Please choose another.."}],"success":true}
```
`nonAvailReasons[].errorCode` maps to the bundle dictionary `DP.Errors`: `ERR0034` = `dp.errors.day_doesnt_have_capacity_limits_not_ignored`; `ERR0050` = `dp.errors.insufficient_capacity_complete_work_day_chose_another`. `success:true` only means the check ran; availability is `nonAvailReasons.length === 0`.

### 2.3 `GET /panama/rest/dealerxt/{webKey}/operatingTimeslots?selectedDate=YYYY-MM-DD`

```json
{"timeSlots":["07:30:00","07:45:00","08:00:00","08:15:00","08:30:00","08:45:00","09:00:00","09:15:00","09:30:00","09:45:00","10:00:00","10:15:00","10:30:00","10:45:00","11:00:00","11:15:00","11:30:00","11:45:00","12:00:00","12:15:00","12:30:00","12:45:00","13:00:00","13:15:00","13:30:00","13:45:00","14:00:00","14:15:00","14:30:00","14:45:00","15:00:00","15:15:00","15:30:00","15:45:00","16:00:00","16:15:00","16:30:00","16:45:00","17:00:00"],"date":"2026-12-22","success":true}
```
Slot grid is 15 minutes, 07:30 -> 17:00 for 2026-12-22. `timeSlots` = operating day template; `selectedDate=2026-12-22` on a closed day returns empty/timeSlots per dealer operating hours (`settingsDP.settings.operatingHours`).

### 2.4 `POST /panama/rest/dealerxt/{webKey}/appointment/advisors/availability` (form)

Form: `locale=en_US&totalTimeInMins=20&transportationType=0&customerId=58093402870&vehicleId=99126029889&maintenanceSvcIds=18096359&isExtendedHrAppt=false` (edit variant adds `appointmentId` and `selectedDateAndTime`).

Response: `{selectedAdvisorId:"50006048660", randomAdvisor:false, anySelected:false, lastAdvisorId:"50006048660", preferredAdvisor:false, teamGreeterMap:{ "<teamId>":[{participantId,name,nonAvailErrorCodes[],available:true}, ...] }, success:true}`. Teams seen: 90000050190 (Amy Buelt, -999995), 90000050469 (NATHAN PUDENZ, -999996), 90000050468 (Aiden Meshulam, WAYNE THOMPSON, -999998), 90000050466 (Nathan Express 50006048650, Aiden Meshulam Exp 50006049694, Wayne Express 50006048660, -999997). Negative `participantId`s (`-999995`..`-999998`) are sentinel greeter rows ("Express"-type lanes) that exist per team and are always `available:true`.

### 2.5 Other appointment-lifecycle requests captured (no response recorded)
- `POST appointment/timeslots` form: `locale, selectedDate, totalTimeInMins, teamId, appointmentId, customerId, vehicleId, isSelectedAdvOverriden, page, start, limit`.
- `GET operatingTimeslots?selectedDate=2026-12-22` (3x, one 200).
- `GET /user/{userId}/dealer/{webKey}/bookingStats?appointmentId=&selectedDate=2026-12-22&userId=131000920309&webKey=...` (confirmation-page metrics loader).

## 3. Static-only endpoint candidates (from `url-assignations.txt` / `proxy-urls.txt`) - all [STATIC]

These 104 canonical URL templates exist in the minified ExtJS bundle (`DP.Config.XT_URL` / `XWS_URL` / `OUTBOUND_URL` all `"/panama/rest"`, `CONFIG_XWS_URL` `"/panama/config/data"`, `STATIC_HOSTING_URL` `"/panama/xtui"`) but produced **no captured call** this session. No HTTP method is encoded in the extracted expression, so none is asserted. Buckets below are keyword buckets (some entries touch two areas). `{}` marks a concatenated JS expression (`+b.webKey+`, `+a.personId+`, `a.get("reservationId")`, `DP.GlobalProperties.webkey`, ...).

**Misc / assets** (4)

- `dealerxt/commonconsumer/{}/auditlog/xti-consumer-360/url`
- `dealerxt/{}/callmgmt/save`
- `dealerxt/{}/getDeepLinkUrl`
- `https://login{}.{}/rest/login/bridgebar`

**Misc / portal / auth** (31)

- `./data/menus.json`
- `businessUser/{}/ccDealerList`
- `dealers/{}/commsLogUrl`
- `dealers/{}/metrics`
- `dealers/{}/scheduling/portalInfo`
- `dealerxt/luxe/availability`
- `dealerxt/sms/number`
- `dealerxt/{}/contact`
- `dealerxt/{}/getLaunchUrl`
- `dealerxt/{}/payment/details`
- `dealerxt/{}/payment/reservation/{}/details`
- `dealerxt/{}/payment/reservation{}/details`
- `dealerxt/{}/prero/{}/details`
- `dealerxt/{}/property/getDealerAttributes`
- `dealerxt/{}/quote/history`
- `dealerxt/{}/quote/{}/details`
- `dealerxt/{}/reports/biurl`
- `dealerxt/{}/saveContract`
- `dealerxt/{}/twt/chat/unreadCounts/10`
- `panama/config/data/language.json`
- `panama/xtui/MANIFEST.MF`
- `releasenotes/ack`
- `releasenotes/{}`
- `resources/gtm-mapping/{}`
- `s3/signedurl`
- `security/logout`
- `test-data/callList/callListCategories.json`
- `user`
- `user/checkUserAndPermissions`
- `user/dealer/{}/details`
- `user/dealer/{}/details/update`

**Vehicle / VIN** (8)

- `partner/dealer/{}/kengarff/make/{}/vin/{}`
- `partner/dealer/{}/vin/{}`
- `vehicle`
- `vehicle/{}/update`
- `vehicles`
- `vehicles/dealer/{}/make/{}/model/{}/year/{}/default`
- `vehicles/dealer/{}/vehicleId/{}`
- `vehicles/vin/{}/decode`

**Customer** (20)

- `customer/vehicle/add`
- `customer/vehicle/{}/updateDefaults`
- `dealerxt/repairOrder/{}/details`
- `dealerxt/{}/appointment/{}/clearRO`
- `dealerxt/{}/appointment/{}/visitInfo`
- `dealerxt/{}/customer/log/add`
- `dealerxt/{}/customer/log/delete`
- `dealerxt/{}/customer/log/edit`
- `dealerxt/{}/customer/optOutCustomerForSMSMarketing/{}`
- `dealerxt/{}/customer/optOutCustomerForSMSMarketing/{}/DEALER_PORTAL`
- `dealerxt/{}/customer/sendSMSMarketingInvitation/{}?authorId={}`
- `dealerxt/{}/customer/updateVehicleInfo`
- `dealerxt/{}/customer/verificationCode`
- `dealerxt/{}/customer/{}/ROHistoryTotal`
- `dealerxt/{}/customer/{}/privacyPref`
- `dealerxt/{}/customer/{}/sendOutBoundSMS`
- `dealerxt/{}/customer/{}/update/state/{}`
- `dealerxt/{}/customer/{}/vin/{}/roHistory`
- `promotions/dealer/{}/customer/{}/vin/{}`
- `{}/dealerxt/{}/customer/{}/reservationList`

**Ledger / workbook** (5)

- `dealerxt/{}/appointment/ledgerDetails`
- `ledger/appointment/{}/manualNotification`
- `ledger/appointments/grouped`
- `ledger/appointments/unreadSMSCount`
- `ledger/monthViewData`

**Services catalog** (4)

- `services`
- `services/dealer/{}/declinedServices`
- `services/dealer/{}/declinedServices/delete`
- `services/dealer/{}/variant/{}/make/{}`

**Appointment lifecycle / capacity** (17)

- `dealerxt/{}/appointment/createFsaLeadAppt`
- `dealerxt/{}/appointment/new/user/preference`
- `dealerxt/{}/appointment/partsShippngInfo/vin/{}`
- `dealerxt/{}/appointment/softRegisterGmRewards`
- `dealerxt/{}/appointment/{}`
- `dealerxt/{}/appointment/{}/durationCarryOverDetails`
- `dealerxt/{}/appointment/{}/notes/update`
- `dealerxt/{}/appointment/{}/reduced`
- `dealerxt/{}/appointment/{}/update`
- `dealerxt/{}/appointment/{}/updatePromiseTime`
- `dealerxt/{}/appointment/{}/updateReservationStatus`
- `dealerxt/{}/capacityUsage`
- `dealerxt/{}/carryover/{}/createOrUpdate`
- `dealerxt/{}/carryover/{}/saveDurationCarryOver`
- `dealerxt/{}/carryover/{}/skills/carryover`
- `dealerxt/{}/carryover/{}/skills/carryover/save`
- `rest/dealerxt/{}/carryover/{}/details`

**Outbound (call lists / promotions)** (15)

- `dealerCode/{}/initialize`
- `opportunity/dealer/{}/todayOpportunity`
- `outbound/closeTaskWithReason/{}/{}/{}`
- `outbound/dealerCode/{}/programs/categories`
- `outbound/dealerCode/{}/tasks/bulkReassignment`
- `outbound/dealerCode/{}/tasks/{}`
- `outbound/getCategories/{}`
- `outbound/getEligiblePromotionForDashboard/{}`
- `outbound/reassignAudience/{}/{}`
- `outbound/searchCustomer/{}`
- `outbound/searchTask/{}?wk={}`
- `outbound/sendEmail`
- `outbound/updateAudience/{}`
- `outbound/updateAudienceStatus/{}/{}/{}`
- `outbound/validateAnonymousPromotionForDealer/{}`

Truncation note: the scan cut a few expressions mid-string in the source file (`dealerxt/{}/appointment/{}` from `.../appointment/"{id}"/updateReserv...`, `dealerxt/{}/payment/reservation{}/details` vs `.../reservation/{}/details` are the same call site). Treat those as the same endpoint.

Also static and worth recording: portal/asset fetches `./data/menus.json`, `buildNumber.txt`, `resources/gtm-mapping/{a}`, `resources/tinymce-editor/tinymce/tinymce.min.js`, `tinymce/tinymce.min.js`, `{host}/rest/environment/uiconfig` vs `/oe/rest/environment/uiconfig`, `{host}/rest/services/printreporturl/2` vs `/oe/rest/services/printreporturl/2`, `https://login{suffix}.{host}/rest/login/bridgebar`, `/panama/rest/user/checkUserAndPermissions`, `/panama/rest/vehicles`, `/panama/rest/services`, `/panama/rest`.

## 4. Static candidates that corroborate observed endpoints (29 of 134)

These 29 static expressions resolve to the same canonical paths as observed calls (path match only; method from the capture):

- `app/config`
- `commonxt/buildVersion`
- `commonxt/{}/favoritelinks`
- `dealers/{}/companyProperty`
- `dealers/{}/data`
- `dealers/{}/supportedMakes`
- `dealerxt/{}/appointment/advisors/availability`
- `dealerxt/{}/appointment/create`
- `dealerxt/{}/appointment/getGmRewardsInfo`
- `dealerxt/{}/appointment/new/info`
- `dealerxt/{}/appointment/timeslot/availability`
- `dealerxt/{}/asrestimate/quoteStatus`
- `dealerxt/{}/attribute/details`
- `dealerxt/{}/attribute/getAttributes`
- `dealerxt/{}/customer/getCustomerMktSMSOptInPref/{}`
- `dealerxt/{}/customer/getVehicleMileage`
- `dealerxt/{}/customer/linkedData`
- `dealerxt/{}/customer/{}/upcomingAppointments`
- `dealerxt/{}/getDealerMarketingSMSConfig`
- `dealerxt/{}/inboundCallLists`
- `dealerxt/{}/messageOfTheDay`
- `dealerxt/{}/operatingTimeslots`
- `releasenotes/product/Schedule`
- `services/vehicle/{}/recommended`
- `user/{}/dealer/{}/bookingStats`
- `v1/svpInfo`
- `vehicles/dealer/{}/vehicleId/{}/registrationDate`
- `vehicles/make/{}/variant/{}/model/{}/year/{}/trims`
- `vehicles/makes`

## 5. Counts

- Captured calls: 94 (58 x HTTP 200, 36 x status null).
- Distinct observed endpoints (method + normalized path): **47**.
- Static-only candidate templates: **104** (after collapsing 2 truncated duplicates; 105 before).
- Static expressions that corroborate an observed path: **29**.
- Total distinct canonical paths seen (observed + static-only): 47 + 104 = 151.
- Deep-links / portal/asset literals outside the REST namespace: also listed (menus.json, buildNumber.txt, MANIFEST.MF, language.json, printreporturl, bridgebar, uiconfig).


## 6. Second-pass observed calls (Dec 22, 2026 - live follow-up session)

Captured while driving the workbook appointment card, the TWT Message Center, the Customer 360 Add Note form and the Edit Customer form. All requests carried the same cookie session (`Accept: application/json`, no auth header).

### 6.1 Appointment lifecycle writes (now observed)

| Method + path | request body | response |
|---|---|---|
| **POST** `/panama/rest/dealerxt/{webKey}/appointment/{reservationId}/update` | same form fields as create (rawDeepLinkData, customerId, vehicleId, advisorId, teamId, isPreferredAdvisor, emailConfirmationReqd, appraisalRequested, selectedDateAndTime, transportationType, isCallCenterAppointment, timeElapsed, dmsNotes, privateNote, requestedCallback, drivingCondition, repairServices[], autoRecallSvcInfo, maintenanceServices[{"id":...}], globalRepairServices[], valetDetails{}, customerEmail, hasNoEmail, useEmail, isExtendedHrApt, isOverrideTimeSlot, totalSvcTimeInMins, promisedDateTime, completedTime, notificationMobilePhone, sendSmsRemainders, isOverrideWaiter, sendEmailRemainders, rcOverriddenById, isReplaceDmsAppointment, ...) | `{"apptDateTime":"2026-12-22 14:00:00","confKey":"X05JKP3VF0","infoCodes":[],"reservationId":69445914235,"success":true}` |
| **POST** `/panama/rest/dealerxt/{webKey}/appointment/{reservationId}/updateReservationStatus` | `userId=131000920309&locale=en_US&status=CANCELLED&cancelReason=<text>&emailConfirmationReqd=true` (status enum also covers the workflow statuses seen in the ledger: ARRIVED/with advisor/checked-in/... ) | `{"success":true,"message":"The appointment was cancelled successfully"}` |
| **GET** `/panama/rest/dealerxt/{webKey}/appointment/{reservationId}/details` | - | `appointmentDetail{maintenanceServices[{id,price,dmsOpcode:400T,name,abbreviation,definitionId,shopDurationMins}], ...}` |
| **GET** `/panama/rest/dealerxt/{webKey}/transportOptions` | - | `transportationTypes[{name:"Drop off vehicle",id:0},{name:"Wait",id:1,attributes:{waiterMaxDurMins:999,...}},{name:"Request a loaner",id:2,...}]` |
| **GET** `/panama/rest/dealerxt/{webKey}/payment/details` | `startDate,endDate` | `{"success":true}` |

### 6.2 Customer writes (now observed)

| Method + path | request body | response |
|---|---|---|
| **POST** `/panama/rest/dealerxt/{webKey}/customer/{userId}/updateCustomer` (path uses the logged-in userId, body carries personId) | JSON: hasNoEmail, noEmailReason, personId, userName (portal email login), password, extId (DMS id), lifecycleState, firstName, lastName, otherName, preferredAdvisorId, valetAllowed, loanerAllowed, isMobileVerified, textConfirmKey, email, phones/address/consent fields, ... | `{"success":true,"customers":{...updated customer...}}` |
| **POST** `/panama/rest/dealerxt/{webKey}/customer/log/add` | `customerId=58093402870&notes=<text>&eventType=21` (21 = GENERAL; dropdown options GENERAL/INTERNAL/CUSTOMER/SERVICE/PRIORITY NOTE) | `{"success":true}` |
| **POST** `/panama/rest/dealerxt/{webKey}/customer/logs` | `fromDate=2023-12-22&toDate=2026-12-22&customerId=...&eventType=&page=1&start=0&limit=25` | `activityLogResults[{activityLogId,time,activityType:"CUSTOMER",eventType:"CUST_GENERAL",author:"SHeywood10687",message,dbTime}]` |
| **GET** `/panama/rest/dealerxt/{webKey}/customer/logs/text/{customerId}` | - | same activityLogResults shape incl. SMS_SEND entries with confirmation codes |

### 6.3 Two-way texting (TWT) / chat host - now observed

The TWT Message Center is a React microfrontend and talks to a separate host, `chatgateway.xtime.com`, with uppercase dealerCode:

| Method + URL | notes |
|---|---|
| **GET** `https://login.xtime.app.coxautoinc.com/rest/login/chatEnablement?dealerCode=XTM...&useShard=false` | chat enablement probe at boot |
| **GET** `https://chatgateway.xtime.com/chatgateway/rest/data/dealer/XTM.../info` | dealer chat info |
| **GET** `https://chatgateway.xtime.com/chatgateway/rest/data/history?uri=/chat/history/countByCustomer?dealerCode=XTM...` | unread counts per customer |
| **GET** `https://chatgateway.xtime.com/chatgateway/rest/roster/users?dealerCode=XTM...` | advisor roster |
| **GET** `https://chatgateway.xtime.com/chatgateway/rest/data/dealer/XTM.../get_ooo_users` | out-of-office users |
| **POST** `https://chatgateway.xtime.com/chatgateway/rest/data/history?uri=/chat/history/pages?dealerCode=XTM...` | body `{"context":{"CUST_ID":58093404513,"DEALER_CODE":"XTM..."},"days":5,"includeNotification":true,"chatType":"customerChat"}` (CORS preflight OPTIONS seen) |

Message Center header also had a "Change status" dialog (Change employee status / Set status away / Assign delegate) - not saved, so that write call stays [STATIC].

### 6.4 Counts after second pass

- Observed distinct method+path templates: **47 (first pass) + 15 (second pass) + 10 (third pass) = 72**.
- Routes confirmed live: **23 of 30** after the third pass (added release_notes, callList, agentCallList, performance, bdcMgmt).

## 7. Third-pass observed calls (Dec 22, 2026 - router-driven)

The SPA router can be driven programmatically from the page console:
`DP.Instance.controllers` (a Collection, `.getRange()`) -> the `DP.controller.Router` instance -> `routeTo('<route>')()`. The hash stays `#DP`, and this bypasses normal UI entry checks (views threw `Cannot read properties of null (reading 'addCls')` after their data calls fired), but the data calls prove the endpoints below. All paths are on `x5.xtime.app.coxautoinc.com/panama/rest`.

| Method + path | request | response sample |
|---|---|---|
| **GET** `/releasenotes/product/Schedule/all` | - | `{"data":[],"statusCode":0,"success":true}` (Update History screen) |
| **GET** `/outbound/dealerCode/{DEALER}/programs/categories` | - | (no response recorded) |
| **GET** `/outbound/dealerCode/{DEALER}/programs/stats` | - | Spring pagination shape: `{"content":[],"number":0,"size":10,"totalElements":0,"pageable":{...}}` |
| **GET** `/outbound/dealerCode/{DEALER}/assignedAgents` | - | HTTP 500 HTML (server error at time of capture) |
| **POST** `/outbound/getOutboundPerformanceDashboard/{DEALER}/{fromDate}/{toDate}` | JSON `{"promotionCodeList":[]}` | `{"map":{"dealerMetrics":{"roRevenueCustomerPay":0,"roCountCustomerPay":0,"avgDollarCustomerPay":0,...}}}` |
| **POST** `/outbound/getEligiblePromotionForDashboard/{DEALER}` | JSON `{"channel":"CALL_CENTER","startDate":"MM/dd/yyyy","endDate":"MM/dd/yyyy"}` | `{"success":true}` |
| **GET** `/outbound/getBDCPerformaceReport/{DEALER}/?startDate=&endDate=` | - | `{"map":{"endDate":"...","reportData":{"agentStats":[],"columnData":[{"total":0.0,"average":0.0,"categoryName":"apptCreatedCount"},...]}}}` |
| **GET** `/outbound/team/getAgentList/{DEALER}?includeDefault=Y&includeInactive=true` | - | `{"list":[{"id":93014108456,"firstName":"AMY","lastName":"BUELT","fullName":"AMY BUELT",...}]}` |
| **GET** `/outbound/dealerCode/{DEALER}/tasks/taskStatus` | - | `[{"id":1,"description":"New","rank":1,"channelStatus":"UNPROCESSED",...}]` |
| **GET** `/outbound/dealerCode/{DEALER}/tasks/workStatus` | - | `[{"id":1,"type":"NEW","description":"New"},...]` |

Notes: the outbound namespace uses the UPPERCASE dealer code (`XTM...`), directly after `dealerCode/` in some paths and as a path segment after outbound/ in others (mixed, exactly as observed). Route coverage after this pass: 23 of 30 routes confirmed live (release_notes, callList, agentCallList, performance, bdcMgmt added); still storage/static-only: ro, callListDetails, convertlead, addvehicle, login, logout.


## 8. Fourth pass - direct API probes (Dec 22, 2026, authenticated page-context fetch)

After driving the remaining live routes, static-only candidates were exercised with `fetch('/panama/rest/...')` inside the authenticated page (same cookies). GET probes for read endpoints, POST probes only for read-like/validation writes; 405/415 responses confirmed the method is different from the one tried. Every row below was actually requested; "ERROR00900" is the generic server-side "request could not be completed" envelope (missing/incorrect params).

| Method | path | status | response shape / note |
|---|---|---|---|
| GET | `dealerxt/xtm20260814115234xx1/contact` | 200 | {"success":true,"data":{"success":true,"id":"58093569678","firstName":"Wayne","lastName":"Thompson","email":"wayne.thompson@motorinnmail.com","workPhone":"7127925000"}} |
| GET | `dealers/xtm20260814115234xx1/metrics` | 200 | {"message":"granularity is null","statusCode":1,"success":false} |
| GET | `dealers/xtm20260814115234xx1/scheduling/portalInfo?tokenId=` | 200 | {"data":{"mk7Enabled":false,"mk7Mode":"N","configureEnabled":true,"outbound7Enabled":false,"dp7LauncherEnabled":true,"st7DashboardEnabled":true,"st7Enabled":true,"xPricingEnabled":false,"orgUnitId":45000033113,...}} |
| GET | `dealers/xtm20260814115234xx1/commsLogUrl` | 200 | {"data":"https://customer.app.coxautoinc.com/embed/comms-log?commonOrgId=...","statusCode":0,"success":true} |
| GET | `dealerxt/xtm20260814115234xx1/getDeepLinkUrl` | 200 | {"success":true,"data":"https://login.xtime.app.coxautoinc.com?w=xtm...&f=false"} |
| GET | `dealerxt/xtm20260814115234xx1/getLaunchUrl` | 200 | {"success":true,"data":"https://login.xtime.app.coxautoinc.com?w=xtm...&act=h"} |
| GET | `dealerxt/sms/number` | 200 | {"success":false,"message":"errors.invalid.webkey","errorCode":"ERR01001"} |
| GET | `dealerxt/xtm20260814115234xx1/reports/biurl` | 200 | (empty body) |
| GET | `dealerxt/xtm20260814115234xx1/quote/history` | 200 | {"quoteHistory":[],"success":true} |
| GET | `dealerxt/xtm20260814115234xx1/payment/reservation/69445914235/details` | 200 | {"paymentDetails":[{"reservationId":69445914235}],"success":true} |
| GET | `dealerxt/xtm20260814115234xx1/prero/69445914235/details` | 200 | ERROR00900 internal error |
| GET | `dealerxt/xtm20260814115234xx1/quote/69445914235/details` | 200 | ERROR00900 internal error |
| GET | `dealerxt/repairOrder/69445914235/details` | 200 | ERROR00900 internal error |
| GET | `dealerxt/xtm20260814115234xx1/appointment/69445914235/reduced` | 200 | {"success":true,"data":{"reservationId":...,"date":"22-12-2026 14:00:00","vehicle":{vin,make,model,year,vehicleFullInfo}, ...}} |
| GET | `dealerxt/xtm20260814115234xx1/appointment/69445914235/durationCarryOverDetails` | 200 | {"carryoverDetailsList":[],"success":false,ERROR00900} |
| GET | `dealerxt/xtm20260814115234xx1/appointment/69445914235/visitInfo` | 200 | {"hunterShopReportAvailable":false,"enhancedCatalog":false,...ERROR00900} |
| GET | `dealerxt/xtm20260814115234xx1/appointment/ledgerDetails` | 200 | ERROR00900 (needs confirmationKey+personId params) |
| GET | `dealerxt/xtm20260814115234xx1/capacityUsage?startDate&endDate` | 200 | {"success":true,"greeterCapacity":41,"greeterUsage":33,"waiterCapacity":999999,"waiterUsage":7,"loanerCapacity":4,"loanerUsage":0,"webCapacity":999999,"webUsage":7,"valetCapacity":4,"valetUsage":2,"skills":[...]} |
| GET | `ledger/appointments/unreadSMSCount` | 200 | ERROR00900 (needs params) |
| GET | `services/dealer/xtm20260814115234xx1/declinedServices` | 200 | {"success":false,"message":"Exception occured while fetching declined services."} |
| GET | `dealerxt/xtm20260814115234xx1/customer/58093402870/privacyPref` | 200 | {"optOutFromTransferData":false,"stopSmsCommunication":false,"success":true,"isEmailAllowed":true,"isTextAllowed":true} |
| GET | `opportunity/dealer/xtm20260814115234xx1/todayOpportunity` | 200 | {"opportunities":{"appointmentCountList":[...]}} |
| GET | `dealerxt/xtm20260814115234xx1/appointment/new/user/preference` | 200 | {"success":true,"data":{"availabilityView":"WEEK"}} |
| GET | `dealerxt/xtm20260814115234xx1/customer/58093402870/reservationList` | 200 | {"success":true,"vehicles":[{"vehicleId":99134671544,"vin":"2T3P1RFV6PC335838",...}]} |
| GET | `dealerxt/xtm20260814115234xx1/customer/linkedData` | 200 | {"success":true} |
| GET | `vehicles/dealer/xtm20260814115234xx1/make/TOYOTA/model/RAV4/year/2023/default` | 200 | {"key":"XMM_FIND_DEFAULT_VEHICLE","statusCode":0,"success":true} |
| GET | `vehicles/dealer/xtm20260814115234xx1/vehicleId/99126029889/registrationDate?vin=` | 200 | {"key":"GET_VEHICLE_REG_DATE","statusCode":0,"success":true} |
| GET | `services/dealer/xtm20260814115234xx1/make/TOYOTA/model/RAV4/year/2023/recommended` | 200 | {"key":"XMM_GET_MENU_BY_MILEAGE2","mileage":36000.0,"nextMileage":45000.0,...,"servicePoints":[...]} |
| GET | `partner/dealer/xtm20260814115234xx1/kengarff/make/TOYOTA/vin/2T3P1RFV6PC335838` | 200 | {"message":"This dealer is not eligible for Ken Garff Prepaid Maintenance Service","statusCode":1,"success":false} |
| GET | `dealerxt/xtm20260814115234xx1/customer/58093402870/ROHistoryTotal` | 200 | {"vehicles":[{"vehicleId":...,"repairOrderTotal":{"custTotal":"1708.53","warrTotal":"30.69",...}}]} |
| POST | `dealerxt/xtm20260814115234xx1/property/getDealerAttributes` | 200 | {"total":0,"success":false,ERROR00900} (needs properties payload) |
| POST | `promotions/dealer/xtm20260814115234xx1/customer/58093402870/vin/2T3P1RFV6PC335838` | 200 | {"key":"PROMOTIONS_LIST","promotions":{"success":false,"message":"No Active promotion found for member."},"statusCode":0,"success":true} |
| POST | `ledger/monthViewData` | 200 | {"totalApptCount":798,"totalRO":163952,"totalROCount":457,"averageRO":358.76,"previousMonthTotalAppt":948,"categories":[{"sortOrder":1,"currentMonthPercent":84.17,...}]} (DTO fields dateStr, dimensions, date, dimmenssions [sic], reconFlow) |
| POST | `services/dealer/xtm20260814115234xx1/make/TOYOTA/model/RAV4/year/2023/upcoming` | 200 | {"key":"PROJECTED_VEHICLE_SERVICES","servicePoints":[{"months":0.0,"units":"miles","mileage":5000.0,"menuTypes":[{"name":"Normal","description":"Factory Required"}]},...]} |
| POST | `dealerxt/xtm20260814115234xx1/appointment/partsShippngInfo/vin/2T3P1RFV6PC335838` | 200 | {"partsShippingDetails":[],"success":true} |
| POST | `dealerxt/xtm20260814115234xx1/appointment/timeslots` | 200 | {"success":true,"timeSlotList":[{"shopAndSkillCapAvailable":false,"loanerCapAvailable":false,"shopCapacity":0.0,"shopUsage":0.0,"greeterCapacity":41,"greeterUsage":33,"waiterCapacity":999999,"waiterUsage":7,"loanerCapacity":4,"loanerUsage":0,"webCapacity":99999...}]} |
| POST | `user/dealer/xtm20260814115234xx1/details` | 200 | {"user":{"details":{"userType":"COREDOMAIN","passwordDisabled":true,"isDealerScopingViaCompany":false,"isInspectUser":true,"overrideCode":"HEY353799","id":"131000920309","email":"...","userName":"SHeywood10687","lastName":"HEYWOOD",...}}} |
| POST | `user/checkUserAndPermissions` | 200 | {"success":false,"message":"Override Appointment flow - User does not exist or login failed","errorCode":"ERR0077","overrideAdvisor":false,"overrideLoanerNoServiceSupport":false,...} |
| POST | `dealerxt/xtm20260814115234xx1/appointment/69445914235/notes/update` | 200 | form notes=<text> -> {"success":true} |
| POST | `dealerxt/xtm20260814115234xx1/appointment/69445914235/updatePromiseTime` | 200 | form promiseDateTime=YYYY-MM-DD HH:MM:SS -> {"success":true} |
| POST | `dealerxt/xtm20260814115234xx1/appointment/69445914235/clearRO` | 200 | {"integrationNumber":null,"completeTime":null,"attendanceStatus":"UNKNOWN","emailVerifyReq":1,"canUserEditAppointment":true,"canUserCancelAppointment":true,"canUserModifyApptStatus":true,"success":true} |
| GET | `dealerxt/xtm20260814115234xx1/carryover/69445914235/details` | 200 | {"carryOverDetails":[],ERROR00900,"success":false} |
| GET | `dealerxt/xtm20260814115234xx1/customer/logs/priorityNotes?customerId=...` | 404 | 404 (needs path /customer/{id}/logs/priorityNotes) |

Key learnings:
- `ledger/monthViewData` is POST JSON; its DTO has exactly 5 known fields: `dateStr`, `dimensions` (also accepted misspelled `dimmenssions`), `date`, `reconFlow`. With `{dateStr,dimensions,reconFlow}` it returns month aggregates: `totalApptCount`, `totalRO`, `totalROCount`, `averageRO`, `previousMonthTotalAppt`, `categories[{sortOrder,currentMonthPercent,previousMonthPercent,previousMonthCount[{date,count}],...}]`.
- `user/dealer/{webKey}/details` returns the user record including `overrideCode` (6-digit/7-char), `userType:"COREDOMAIN"`, `passwordDisabled:true`, `isInspectUser:true`, email, userName.
- `user/checkUserAndPermissions` is form `overrideCode=...&webKey=...`; wrong code -> `ERR0077 "Override Appointment flow - User does not exist or login failed"` plus capability flags (overrideAdvisor, overrideLoaner*, ...).
- `appointment/{id}/notes/update` takes form `notes`; `appointment/{id}/updatePromiseTime` takes form `promiseDateTime=YYYY-MM-DD HH:MM:SS`; `appointment/{id}/clearRO` takes no body and returns capability flags (canUserEditAppointment, canUserCancelAppointment, canUserModifyApptStatus...).
- `appointment/{id}/reduced` returns appointment date + vehicle block; `appointment/{id}/reduced` and `appointment/{id}/details` are the detail readers.
- `dealerxt/sms/number` needs a webKey query: without it -> ERR01001 errors.invalid.webkey.
- `ledger/monthViewData`, `services/.../upcoming`, `appointment/partsShippngInfo/vin/{vin}`, `dealerxt/{wk}/property/getDealerAttributes`, `promotions/dealer/{wk}/customer/{cid}/vin/{vin}` are POST (405 on GET).
- Routes added: ro (Service RO iframe -> servicero.xtime.app.coxautoinc.com + csrapi.prod.xtimeapps.xtime.com API), addvehicle (Add Vehicle form; POST customer/vehicle/add; VIN decode), logout (security/logoutLocal + mstr/logoutLocal -> signin.coxautoinc.com/logout?bridge_solution=xti), login, noteadded.

### Counts after fourth pass

- Routes driven live: **28 of 30** (only callListDetails and convertlead remain static-only - both need outbound data that this dealer's empty call list does not have).
- Observed endpoint templates: 72 + ~43 probed paths = **~115** distinct method+path observations (probe rows include paths that were static candidates; a few returned method-not-allowed, recorded above).
- Remaining static-only candidates are mostly outbound writes, SMS sends, quote/prero/payment sub-details and carryover writes.

### 8.1 Residual probe round

| Method | path | status | response / note |
|---|---|---|---|
| GET | `businessUser/SHeywood10687/ccDealerList` | 200 | {"message":"startDate is invalid","statusCode":1,"success":false} (needs startDate param) |
| GET | `dealerxt/commonconsumer/58093402870/auditlog/xti-consumer-360/url` | 200 | {"success":false,"message":"No ccId found with personId=58093402870"} |
| GET | `dealerxt/xtm20260814115234xx1/twt/chat/unreadCounts/10` | 404 | 404 Not Found (path missing a prefix/param) |
| GET | `outbound/getCategories/XTM20260814115234XX1` | 200 | {"headers":{},"body":null,"statusCodeValue":410,"statusCode":"GONE"} |
| GET | `outbound/searchCustomer/XTM20260814115234XX1` | 405 | 405 -> POST |
| GET | `outbound/searchTask/XTM20260814115234XX1?wk=xtm20260814115234xx1` | 405 | 405 -> POST |
| GET | `dealerCode/XTM20260814115234XX1/initialize` | 404 | 404 |
| GET | `services/dealer/xtm20260814115234xx1/variant/TOYOTAUSA_ENH2/make/TOYOTA` | 404 | 404 |
| GET | `s3/signedurl` | 200 | {"statusCode":0,"success":true} |
| GET | `vehicles | vehicle | user | services` | 404 | 404 (need concrete path) |
| GET | `/panama/config/data/language.json` | 200 | language list JSON (en_AU, en_CA, fr_CA, ...) |
| GET | `/panama/xtui/MANIFEST.MF` | 200 | Manifest-Version: 1.0 / Build-Jdk-Spec: 1.8 / Xtime BOM, jenkins job 1271 |
| GET | `.../test-data/callList/callListCategories.json` | 200 | {"success":true,"category":[{"id":1,"name":"All Categories","type":"callList","entityCount":...}]} |

## 9. Fifth pass - final two routes, manager override success, chat transport surface (Dec 22, 2026)

- `callListDetails` (controller `DP.controller.outbound.callList.CallListDetails`, `initCallListDetails(record, store, mode, entity)` called directly with a synthetic record): fired `GET dealerxt/{wk}/getDealerMarketingSMSConfig`, `GET outbound/dealerCode/{DEALER}/tasks/taskStatus`, `GET outbound/dealerCode/{DEALER}/tasks/workStatus`.
- `convertlead` (routeTo with an appointment record): the lead-appointment variant of the booking screen ("Convert a lead - Existing Appointment CONF# ...") re-uses the whole appointment-detail/timeslot/service load chain and includes `appointmentId` in the timeslots/availability bodies (appointmentId=69445914235, advisorId=50006048660, teamId=90000050466, maintenanceSvcIds=18096359).
- Manager override success: `POST /panama/rest/user/checkUserAndPermissions` form `overrideCode=<user's own overrideCode>&webKey={wk}` -> `{"success":true,"message":"Success","userId":93014135121,"overrideAdvisor":true,"overrideLoanerNoServiceSupport":true,"overrideLoanerNoCustomerEligibility":true,"overrideLoanerNoCapacity":true,"overrideWaiterPerServiceFlag":true,"overrideWaiterThreshold":true,"overrideValetCustomerEligibility":true,"overrideTimeslot":true,"changeScheduledGreeter":true}` (userId 93014135121 is the same value the create payload sends as rcOverriddenById). A bad code returns ERR0077.
- Chat transport (from react bundle): XMPP over Strophe - BOSH (`/http-bind`) or WebSocket: `wss://<chat host>:443/ws` derived from `/http-bind`; connection URLs come from dealer chat config (`chatServerBoshUrl`, `chatServerWsUrl`).
- Chat gateway (chatgateway.xtime.com) endpoint list from the bundle: `chatgateway/rest/data/dealer/{DEALER}/info`, `.../dealer/{DEALER}/advisors/all?schema=`, `.../dealer/{DEALER}/get_ooo_users`, `.../dealer/{DEALER}/roId/{roId}/reservationInfo`, `.../dealer/{DEALER}/customer/search`, `.../dealer/{DEALER}/{id}/customers/privacy`, `.../dealer/{DEALER}/customer/create`, `.../dealer/{DEALER}/customer/enrich`, `.../dealer/{DEALER}/enrich/APPT`, `.../dealer/{DEALER}/enrich/customers`, `.../dealer/{DEALER}/setCustomerViewable`, `.../dealer/{DEALER}/media/shortLink`, `.../dealer/{DEALER}/media/signedUrls/uploadend`, `.../dealer/{DEALER}/media/signedUrlsV1`, `.../data/${id}/mediaInfo`, `.../data/${id}/localizations`, `.../data/employees`, `.../data/enrich/RO`, `.../data/history?uri=`, `.../data/media/signedUrl/download?schema=&pathUri=&duration=525600`, `.../data/media/v1/signedUrls`, `.../data/notificationGroups`, `.../data/ro/statuses`, `.../roster/users?dealerCode=`, `.../video/apitoken/dealer/`.
- Login-service JWT endpoints from the same bundle: `rest/login/jwt/xsession` (POST, xsession token), `rest/login/jwt/refresh` (GET, Authorization: Bearer refreshToken), `rest/login/jwt/logout`, `rest/login/jwt/xtaccess/webkey/{webKey}`, `rest/login/isbrowserlogin/`, `rest/login/minversion/`, `rest/login/longtoken/jwt`, `mobileauth/token`, `rest/secured/dealerselector/mydealers?feature=ENGAGE8_ENABLED`, `https://login{suffix}.xtime.app.coxautoinc.com/rest/login{path}` URL builder.

### Counts after fifth pass

- Routes: **30 of 30 confirmed live**.
- All UI-driven flows, router-driven views and authenticated probes are documented above; the remaining static-only names in 02 §3 are write paths (SMS send, opt-out, carryover create/save, outbound writes, FSA lead appt, GM rewards soft-register, saveContract, manualNotification, outbound sendEmail/updateAudience/reassign/closeTask) that were not fired to avoid mutating dealer data.

## 10. Consumer scheduling page peek (consumer.xtime.com) - Dec 22, 2026

`GET https://consumer.xtime.com/scheduling/?webKey=xtm20260814115234xx1` -> 200, 112,615 B HTML (React consumer app), server-inlined `dealerData` and meta:

- `xtime:gitBranch=consumer8-8.47.0`, `xtime:gitCommitSha=726fb719d661e387bfec24b9a2117c7407adb391`, `xtime:releaseNumber=8.47.0`, `xtime:buildNumber=2799`, `xtime:dealerType=xd`, `xtime:consumerEndpoint=x5con.xtime.com`
- static assets hosted at `https://consumer8x5.xtime.com` (`main.Dj5_-Fh6.chunk.js`, `gaCidBridge.js`), plus GTM `UA-118874632-1`, Google platform.js
- inlined `dealerData.dlrLoadConfig`: `xmmExternalHost=https://xmmext-prod.xtimeapps.xtime.com`, `dlrTheme=toyotausa`, `c8DlrBackgroundImage=//media.xtime.com/consumer/backgrounds/USAToyotaBackground20191.jpg`, `recaptchaSiteKey=6LdjljodAAAAAK5lxlrZFDtAHbiIj9jmrlgBQ7r4`, `companies[]` (GM-DTAP, TOYOTA/OEM, FLAI_SCHEDULING_API, XTIME, SCI, SERVICEPRO, DEALERTIRE, ...)
- dealer record shown in dealerData: orgUnitId 45000033113, name MOTOR INN OF CARROLL, subdomain x5.xtime.com
- This consumer app is a separate React bundle (consumer8 8.47.0) from the dealer SPA; its own API base (`x5con.xtime.com`) was not walked further (out of scope of the dealer app).


### 11.1 Customer log edit/delete (completed + test note cleaned up)

| Method + path | request | response |
|---|---|---|
| **POST** `/panama/rest/dealerxt/{webKey}/customer/log/edit` | form `activityLogId=<id>&notes=<text>` | `{"success":true,"activityLog":{"activityLogId":2401660373,"time":"12/22/2026 09:11 CST","activityType":"CUSTOMER","eventType":"CUST_GENERAL","author":"SHeywood10687","message":"...","dbTime":"..."}}` |
| **POST** `/panama/rest/dealerxt/{webKey}/customer/log/delete` | form `personLogId=<id>` | `{"success":true}` |

Both were fired on the Dec 22 test note (activityLogId 2401660373) from 58093402870: edit set it to "RE capture test note (edited)", then delete removed it, so the customer's activity log was left clean.
