# Changelog

## [0.5.0](https://github.com/codeonym-oss/mediary/compare/v0.4.0...v0.5.0) (2026-12-21)


### Features

* add FastAPI dependencies for the narrow senders ([#109](https://github.com/codeonym-oss/mediary/issues/109)) ([7baa7cf](https://github.com/codeonym-oss/mediary/commit/7baa7cf39e1ac0d42cebcca58113c709b0525b85))
* bind EventHandler to Event; type checkers now reject it for an event that doesn't subclass Event, so add the Event base or declare the handler as `Handler[E, None]`; nothing changes at runtime ([#108](https://github.com/codeonym-oss/mediary/issues/108)) ([d17cb60](https://github.com/codeonym-oss/mediary/commit/d17cb60c1783613b8d3598cc09749d9fae93b48f))
* check that every request has a handler ([#105](https://github.com/codeonym-oss/mediary/issues/105)) ([ebca3a4](https://github.com/codeonym-oss/mediary/commit/ebca3a405e0493a5be170d47318bbe779040b11e))
* let a handler serve every subclass of its notification ([#107](https://github.com/codeonym-oss/mediary/issues/107)) ([47724a1](https://github.com/codeonym-oss/mediary/commit/47724a1bd73428ee3a0fba3a557384f5b7c3e9ed))
* let behaviors wrap each handler of a notification ([#111](https://github.com/codeonym-oss/mediary/issues/111)) ([f2cbab9](https://github.com/codeonym-oss/mediary/commit/f2cbab99fbe00399ec9cd657e809dd064f32cc40))


### Bug Fixes

* accept unhashable and equal behavior instances ([#99](https://github.com/codeonym-oss/mediary/issues/99)) ([51ba435](https://github.com/codeonym-oss/mediary/commit/51ba4355175fe2b0706eead93d81af20aec11bb7))
* build a singleton handler once per event loop, even when its first calls overlap, and await an async handler hidden by a sync wrapper ([#98](https://github.com/codeonym-oss/mediary/issues/98)) ([51f358b](https://github.com/codeonym-oss/mediary/commit/51f358b60f25f0c6fc967849a4cac43f2ff3c3ca))
* keep LoggingBehavior from failing messages, and cap retry delays ([#101](https://github.com/codeonym-oss/mediary/issues/101)) ([6ee9a0a](https://github.com/codeonym-oss/mediary/commit/6ee9a0a0a64c69b0c5eb9b4733c7a439b61f3559))
* keep the default of a handler's or behavior's dependency instead of resolving it; code that relied on the resolver to replace a default, such as `db: Database = None`, must drop the default ([#98](https://github.com/codeonym-oss/mediary/issues/98)) ([51f358b](https://github.com/codeonym-oss/mediary/commit/51f358b60f25f0c6fc967849a4cac43f2ff3c3ca))
* report every error of concurrent and sync handlers ([#102](https://github.com/codeonym-oss/mediary/issues/102)) ([f9b3134](https://github.com/codeonym-oss/mediary/commit/f9b313472bb409edaae55a921d8e861afd671611))
* scan without running __main__, and log the folders skipped ([#100](https://github.com/codeonym-oss/mediary/issues/100)) ([fe3c20f](https://github.com/codeonym-oss/mediary/commit/fe3c20f393b284ed1a3e2ee9c99fc94dfc79c841))


### Documentation

* explain locking a dishka scope for concurrent handlers ([#103](https://github.com/codeonym-oss/mediary/issues/103)) ([a4fc7cc](https://github.com/codeonym-oss/mediary/commit/a4fc7ccefadc05ab1b6518ca7e6945b5d68817a6))


### Build

* **deps-dev:** bump ruff from 0.16.8 to 0.16.9 in the dev-tools group ([#72](https://github.com/codeonym-oss/mediary/issues/72)) ([d8fa3d0](https://github.com/codeonym-oss/mediary/commit/d8fa3d07d46420c10a55f1b6c0413d15f42037e1))
* **deps-dev:** bump the dev-tools group with 3 updates ([#76](https://github.com/codeonym-oss/mediary/issues/76)) ([b3e2fa7](https://github.com/codeonym-oss/mediary/commit/b3e2fa7f18ea426ed1ad1015a538e12f37b7181d))
* **deps:** bump fastapi from 0.141.1 to 0.142.2 ([#73](https://github.com/codeonym-oss/mediary/issues/73)) ([b5f312a](https://github.com/codeonym-oss/mediary/commit/b5f312a9e3910d123475b0c9a1f72111c76616d8))
* **deps:** bump opentelemetry-api from 1.45.0 to 1.45.1 ([#77](https://github.com/codeonym-oss/mediary/issues/77)) ([898591f](https://github.com/codeonym-oss/mediary/commit/898591fcb0454d1474286bd19604911a7fe134b2))

## [0.4.0](https://github.com/codeonym-oss/mediary/compare/v0.3.1...v0.4.0) (2026-09-30)


### Features

* add an Event base and an EventPublisher to mediary.cqrs ([#55](https://github.com/codeonym-oss/mediary/issues/55)) ([#66](https://github.com/codeonym-oss/mediary/issues/66)) ([fe55e6d](https://github.com/codeonym-oss/mediary/commit/fe55e6db3bbc2ad7a8e465c9b657af022579f31a))
* add stream queries to mediary.cqrs ([#56](https://github.com/codeonym-oss/mediary/issues/56)) ([#67](https://github.com/codeonym-oss/mediary/issues/67)) ([606b204](https://github.com/codeonym-oss/mediary/commit/606b2043713424c7d7b57d75affe30e1782ce284))
* bound how many handlers Concurrent runs at once ([#63](https://github.com/codeonym-oss/mediary/issues/63)) ([72f6d2f](https://github.com/codeonym-oss/mediary/commit/72f6d2faf95294f9b9aff1eaf55860ae8e970b9c)), closes [#57](https://github.com/codeonym-oss/mediary/issues/57)
* introspect registrations and kinds, and export Lifetime ([#65](https://github.com/codeonym-oss/mediary/issues/65)) ([1718215](https://github.com/codeonym-oss/mediary/commit/1718215dba742868f241bb933d840309806896bf)), closes [#59](https://github.com/codeonym-oss/mediary/issues/59)

## [0.3.1](https://github.com/codeonym-oss/mediary/compare/v0.3.0...v0.3.1) (2026-09-29)


### Documentation

* link to versioned pages, which Read the Docs serves under /en/stable/ ([#61](https://github.com/codeonym-oss/mediary/issues/61)) ([ac81fb9](https://github.com/codeonym-oss/mediary/commit/ac81fb9fe4e4a9978b56c183e9a67279f9e67a8b))

## [0.3.0](https://github.com/codeonym-oss/mediary/compare/v0.2.1...v0.3.0) (2026-09-29)


### Features

* add CQRS handler and behavior decorators ([#51](https://github.com/codeonym-oss/mediary/issues/51)) ([eab4768](https://github.com/codeonym-oss/mediary/commit/eab4768839181d89da2caafd7a25290393480c39))
* deprecate NotARequest, InvalidHandlerSignature and InvalidBehaviorSignature; use NotAMessage, InvalidHandler and InvalidBehavior ([#52](https://github.com/codeonym-oss/mediary/issues/52)) ([1dc3039](https://github.com/codeonym-oss/mediary/commit/1dc30390e6779d7c5aa0b37a731d95282b2fd7dc))
* deprecate passing Mediator.register's and RecordingMediator.sent_of/published_of/streamed_of's parameters by keyword; pass them positionally ([#52](https://github.com/codeonym-oss/mediary/issues/52)) ([1dc3039](https://github.com/codeonym-oss/mediary/commit/1dc30390e6779d7c5aa0b37a731d95282b2fd7dc))
* deprecate the .cls and .request_type attributes of errors; use .message_type ([#52](https://github.com/codeonym-oss/mediary/issues/52)) ([1dc3039](https://github.com/codeonym-oss/mediary/commit/1dc30390e6779d7c5aa0b37a731d95282b2fd7dc))
* run sync handlers on a worker thread ([#48](https://github.com/codeonym-oss/mediary/issues/48)) ([8d754b7](https://github.com/codeonym-oss/mediary/commit/8d754b7cfdca20ce2997d5057353ffc9a9a3ba6b))
* settle the public API before 1.0: Sender and Publisher protocols, NotificationCall for publish strategies, kinds= names checked, LoggingBehavior logs streams ([#52](https://github.com/codeonym-oss/mediary/issues/52)) ([1dc3039](https://github.com/codeonym-oss/mediary/commit/1dc30390e6779d7c5aa0b37a731d95282b2fd7dc))
* trace messages with OpenTelemetry, mediary[otel] ([#50](https://github.com/codeonym-oss/mediary/issues/50)) ([8df89b4](https://github.com/codeonym-oss/mediary/commit/8df89b4729de478c7e657dc3d1aad9f1939b77d7))


### Documentation

* move to Beta, with a stability policy ([#53](https://github.com/codeonym-oss/mediary/issues/53)) ([d592015](https://github.com/codeonym-oss/mediary/commit/d592015409dba33b663a60e4428ae7279b410c1d))

## [0.2.1](https://github.com/codeonym-oss/mediary/compare/v0.2.0...v0.2.1) (2026-09-26)


### Documentation

* move the docs site to Sphinx + Shibuya on Read the Docs ([#38](https://github.com/codeonym-oss/mediary/issues/38)) ([3082302](https://github.com/codeonym-oss/mediary/commit/3082302c8774a30cda9eb0a5e2a0818527240c16))

## [0.2.0](https://github.com/codeonym-oss/mediary/compare/v0.1.0...v0.2.0) (2026-09-26)


### Features

* add dishka and FastAPI integrations ([#14](https://github.com/codeonym-oss/mediary/issues/14)) ([45a9053](https://github.com/codeonym-oss/mediary/commit/45a9053ff1bec708a9ab0cec0a693a3b03531b4d))
* add stream requests ([#13](https://github.com/codeonym-oss/mediary/issues/13)) ([b6d4e45](https://github.com/codeonym-oss/mediary/commit/b6d4e458ba8dda48cd2faac0fd809e9be885d50c))
* run on trio through AnyIO with mediary[anyio] ([#16](https://github.com/codeonym-oss/mediary/issues/16)) ([6184c1c](https://github.com/codeonym-oss/mediary/commit/6184c1ccb8de40f6b25c9cca544bf2b62d91c66e))


### Documentation

* add documentation site ([#15](https://github.com/codeonym-oss/mediary/issues/15)) ([3bc6b23](https://github.com/codeonym-oss/mediary/commit/3bc6b23f8fb131d905ba42edab458c2a8dd1fe99))

## 0.1.0 (2026-09-26)


### Features

* add built-in logging, retry and timeout behaviors ([#9](https://github.com/codeonym-oss/mediary/issues/9)) ([ee53dd7](https://github.com/codeonym-oss/mediary/commit/ee53dd78ec91b8b872ab415402d0676dab0145d3))
* add RecordingMediator and a pytest plugin ([#11](https://github.com/codeonym-oss/mediary/issues/11)) ([19510e7](https://github.com/codeonym-oss/mediary/commit/19510e78244b212933c1498bb2d4cbcebdeb1041))
* add the CQRS extension pack on a public kinds API ([#10](https://github.com/codeonym-oss/mediary/issues/10)) ([750d425](https://github.com/codeonym-oss/mediary/commit/750d4252a3b8e3fd4376fbc844d86ed4a59757cb))
* discover requests and handlers by package scan ([#5](https://github.com/codeonym-oss/mediary/issues/5)) ([45e1a1f](https://github.com/codeonym-oss/mediary/commit/45e1a1fe3f26553f7d7887ff6bf5d47025ec5000))
* dispatch requests to handlers with a typed send ([#2](https://github.com/codeonym-oss/mediary/issues/2)) ([7d675bf](https://github.com/codeonym-oss/mediary/commit/7d675bfb1981c6eb5842523d3545df504fd5c025))
* publish notifications to all handlers with pluggable strategies ([#8](https://github.com/codeonym-oss/mediary/issues/8)) ([c076c0f](https://github.com/codeonym-oss/mediary/commit/c076c0fe1dbb91bf988b7420a31634fdd04a86f0))
* resolve handlers and dependencies through a pluggable resolver ([#6](https://github.com/codeonym-oss/mediary/issues/6)) ([2ff3d7d](https://github.com/codeonym-oss/mediary/commit/2ff3d7dcbd00ba9d103701f14769cea576a2a28e))
* retry only exceptions marked as retryable ([#28](https://github.com/codeonym-oss/mediary/issues/28)) ([1492fae](https://github.com/codeonym-oss/mediary/commit/1492faebf869a0c7a044988a471db13da90fa8d6))
* wrap handlers in targeted, ordered pipeline behaviors ([#7](https://github.com/codeonym-oss/mediary/issues/7)) ([5daaa3a](https://github.com/codeonym-oss/mediary/commit/5daaa3a0ff5a30e138336706365d59a2c3ef46ac))


### Documentation

* write the README and run its examples in CI ([#12](https://github.com/codeonym-oss/mediary/issues/12)) ([79b0a57](https://github.com/codeonym-oss/mediary/commit/79b0a57ea24c9c66744d3f8c594626cb8fae59ba))


### Build

* scaffold uv project with lint, typecheck, tests and CI ([#1](https://github.com/codeonym-oss/mediary/issues/1)) ([98b91a5](https://github.com/codeonym-oss/mediary/commit/98b91a5d86b6ec5d79533018cacb6c71a76ccdba))
